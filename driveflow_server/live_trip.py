"""Live trip progress from the app while driving (0.6.13-beta13).

The app reports about every km or 60 s: the running trip's distance, driving time
and current road/place. Home Assistant then sees km today, driving time today and
the GPS odometer grow during the trip. One row per vehicle; it is dropped when the
trip ends (the app sends ended=true and then syncs the finished trip) or when it is
older than 15 minutes. Finished trips are never changed.
"""
from __future__ import annotations
import re
import sqlite3
import time

STALE_MS = 15 * 60_000
ID_RE = re.compile(r'^[A-Za-z0-9:_\-.]{1,120}$')


def create_tables(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS live_trips (
        vehicle_key TEXT PRIMARY KEY, vehicle_name TEXT NOT NULL, device_id TEXT NOT NULL,
        trip_id TEXT NOT NULL, started_ms INTEGER NOT NULL, distance_m REAL NOT NULL,
        drive_ms INTEGER NOT NULL, road TEXT, place TEXT, updated_ms INTEGER NOT NULL)""")


def _text(v):
    if v is None:
        return None
    if not isinstance(v, str) or len(v) > 120:
        raise ValueError('ongeldige tekst')
    return v.strip() or None


def store(db: sqlite3.Connection, device: str, payload: dict, now_ms: int | None = None) -> dict:
    from sync_store import vehicle_key
    create_tables(db)
    if not isinstance(payload, dict) or payload.get('format') != 'driveflow-live-trip-v1':
        raise ValueError('onbekend formaat')
    name = payload.get('vehicle')
    if not isinstance(name, str) or not 1 <= len(name) <= 100:
        raise ValueError('ongeldig voertuig')
    key = vehicle_key(name)
    if not key:
        raise ValueError('ongeldig voertuig')
    trip = payload.get('trip_id')
    if not isinstance(trip, str) or not ID_RE.fullmatch(trip):
        raise ValueError('ongeldige rit-ID')
    now = int(now_ms if now_ms is not None else time.time() * 1000)
    if payload.get('ended') is True:
        db.execute('DELETE FROM live_trips WHERE vehicle_key=? AND trip_id=?', (key, trip))
        return {'ok': True, 'ended': True}
    started = payload.get('started_ms')
    dist = payload.get('distance_m')
    drive = payload.get('drive_ms')
    if (type(started) is not int or not 1_500_000_000_000 < started <= now + 300_000 or
            isinstance(dist, bool) or not isinstance(dist, (int, float)) or not 0 <= dist <= 3_000_000 or
            type(drive) is not int or not 0 <= drive <= now - started + 300_000):
        raise ValueError('ongeldige ritvoortgang')
    db.execute('''INSERT INTO live_trips(vehicle_key,vehicle_name,device_id,trip_id,started_ms,distance_m,drive_ms,road,place,updated_ms)
        VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(vehicle_key) DO UPDATE SET
        vehicle_name=excluded.vehicle_name,device_id=excluded.device_id,trip_id=excluded.trip_id,
        started_ms=excluded.started_ms,distance_m=excluded.distance_m,drive_ms=excluded.drive_ms,
        road=excluded.road,place=excluded.place,updated_ms=excluded.updated_ms''',
        (key, name, device, trip, started, float(dist), drive, _text(payload.get('road')),
         _text(payload.get('place')), now))
    return {'ok': True}


def active(db: sqlite3.Connection, now_ms: int | None = None) -> list[dict]:
    """Live trips that are fresh and not yet synced as a finished trip."""
    try:
        rows = [dict(r) for r in db.execute('SELECT * FROM live_trips')]
    except sqlite3.Error:
        return []
    now = int(now_ms if now_ms is not None else time.time() * 1000)
    done = {r[0] for r in db.execute('SELECT id FROM sync_trips')} if rows else set()
    return [r for r in rows if now - r['updated_ms'] <= STALE_MS and r['trip_id'] not in done]
