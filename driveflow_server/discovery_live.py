"""Live Road Discovery status from the DriveFlow app (0.6.13-beta10).

The app reports what only it knows: the road and place it is on now, achievements,
today's daily goals and the latest discovery. Only the newest report is kept
(one row); it is shown as Home Assistant sensors. No trip or discovery data changes.
"""
from __future__ import annotations
import json
import sqlite3

MAX_TEXT = 120
MAX_GOALS = 5


def create_tables(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS discovery_live (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        device_id TEXT NOT NULL, payload TEXT NOT NULL, received_at TEXT NOT NULL)""")


def _text(value, field):
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > MAX_TEXT:
        raise ValueError('ongeldige ' + field)
    value = value.strip()
    return value or None


def _number(value, field, low=0, high=1_000_000):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise ValueError('ongeldige ' + field)
    return value


def validate(payload: dict) -> dict:
    if not isinstance(payload, dict) or payload.get('format') != 'driveflow-discovery-live-v1':
        raise ValueError('onbekend formaat')
    goals = payload.get('daily_goals') or []
    if not isinstance(goals, list) or len(goals) > MAX_GOALS:
        raise ValueError('ongeldige dagdoelen')
    clean_goals = []
    for g in goals:
        if not isinstance(g, dict):
            raise ValueError('ongeldig dagdoel')
        clean_goals.append({
            'name': _text(g.get('name'), 'dagdoel'),
            'difficulty': _text(g.get('difficulty'), 'niveau'),
            'progress': _number(g.get('progress'), 'voortgang', 0, 100),
            'done': bool(g.get('done')),
        })
    return {
        'current_road': _text(payload.get('current_road'), 'weg'),
        'current_place': _text(payload.get('current_place'), 'plaats'),
        'position_at': _text(payload.get('position_at'), 'tijd'),
        'achievements_unlocked': _number(payload.get('achievements_unlocked'), 'prestaties', 0, 10_000),
        'achievements_total': _number(payload.get('achievements_total'), 'prestaties', 0, 10_000),
        'last_achievement': _text(payload.get('last_achievement'), 'prestatie'),
        'daily_goals_date': _text(payload.get('daily_goals_date'), 'datum'),
        'daily_goals_completed': sum(1 for g in clean_goals if g['done']),
        'daily_goals_total': len(clean_goals),
        'daily_goals_streak': _number(payload.get('daily_goals_streak'), 'reeks', 0, 100_000),
        'daily_goals': clean_goals,
        'last_discovery': _text(payload.get('last_discovery'), 'ontdekking'),
        'last_discovery_at': _text(payload.get('last_discovery_at'), 'tijd'),
        'junctions_discovered': _number(payload.get('junctions_discovered'), 'knooppunten', 0, 1000),
        'landmarks_discovered': _number(payload.get('landmarks_discovered'), 'hoogtepunten', 0, 1000),
    }


def store(db: sqlite3.Connection, device: str, payload: dict, now: str) -> dict:
    create_tables(db)
    clean = validate(payload)
    db.execute('INSERT OR REPLACE INTO discovery_live(id,device_id,payload,received_at) VALUES(1,?,?,?)',
               (device, json.dumps(clean, ensure_ascii=False), now))
    return {'ok': True}


def snapshot(db: sqlite3.Connection) -> dict:
    """Fields for /v1/discovery/statistics; empty until the app has reported once."""
    create_tables(db)
    row = db.execute('SELECT payload,received_at FROM discovery_live WHERE id=1').fetchone()
    if not row:
        return {}
    try:
        data = json.loads(row[0])
    except (TypeError, ValueError):
        return {}
    data['live_received_at'] = row[1]
    return {'live_' + k if not k.startswith('live_') else k: v for k, v in data.items()}
