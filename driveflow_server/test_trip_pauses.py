"""Parking pauses per trip (app beta44+): stored additively, excluded from driving time."""
import sqlite3
import unittest
from datetime import datetime, timezone
import sync_store
import detail_store
import snapshot_index


def db():
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    sync_store.create_tables(c)
    snapshot_index.create_tables(c)
    for mod in ('smart_odometer', 'smart_fuel'):
        try:
            __import__(mod).create_tables(c)
        except Exception:
            pass
    return c


def batch(pause=None, end_offset=3_600_000):
    start = int(datetime.now(timezone.utc).timestamp() * 1000) - 4 * 3_600_000
    trip = {'id': 't1', 'started_ms': start, 'ended_ms': start + end_offset, 'distance_m': 30000.0,
            'vehicle': 'VW Caddy', 'category': 'Zakelijk', 'origin': 'gps'}
    if pause is not None:
        trip['pause_ms'] = pause
    return {'format': 'driveflow-trip-sync-v1', 'trips': [trip], 'vehicles': []}


class TripPauseTest(unittest.TestCase):
    def test_existing_table_gets_column_without_losing_rows(self):
        c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row
        c.execute('CREATE TABLE sync_trips (id TEXT PRIMARY KEY, device_id TEXT NOT NULL, vehicle_key TEXT NOT NULL, vehicle_name TEXT NOT NULL, category TEXT NOT NULL, started_ms INTEGER NOT NULL, ended_ms INTEGER NOT NULL, distance_m REAL NOT NULL, origin TEXT NOT NULL, updated_at TEXT NOT NULL)')
        c.execute("INSERT INTO sync_trips VALUES ('old','d','vw_caddy','VW Caddy','Zakelijk',1,2,3,'gps','x')")
        sync_store.create_tables(c)
        row = c.execute("SELECT pause_ms FROM sync_trips WHERE id='old'").fetchone()
        self.assertEqual(0, row[0])

    def test_pause_stored_and_excluded_from_driving_time(self):
        c = db()
        sync_store.save_batch(c, 'dev', batch(pause=15 * 60000), 'now')
        s = detail_store.summary(c)
        self.assertAlmostEqual(45.0, s['totals']['minutes_total'], places=3)
        self.assertAlmostEqual(15.0, s['totals']['pause_minutes_total'], places=3)
        v = s['vehicles'][0]
        self.assertAlmostEqual(15.0, v['last_trip_pause_minutes'], places=3)
        self.assertAlmostEqual(45.0, v['last_trip_minutes'], places=3)

    def test_older_app_without_pause_keeps_stored_value(self):
        c = db()
        sync_store.save_batch(c, 'dev', batch(pause=600000), 'now')
        sync_store.save_batch(c, 'dev', batch(), 'later')
        self.assertEqual(600000, c.execute("SELECT pause_ms FROM sync_trips WHERE id='t1'").fetchone()[0])

    def test_pause_longer_than_trip_rejected(self):
        with self.assertRaises(ValueError):
            sync_store.validate(batch(pause=4_000_000))


if __name__ == '__main__':
    unittest.main()
