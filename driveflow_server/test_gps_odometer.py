"""GPS odometer (confirmed reading + GPS km since) and Smart Odometer difference (0.6.13-beta9)."""
import sqlite3
import unittest
from datetime import datetime, timezone
import sync_store
import detail_store
import snapshot_index
import smart_odometer

NOW = int(datetime.now(timezone.utc).timestamp() * 1000)
DAY = 86_400_000


def db():
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    sync_store.create_tables(c)
    snapshot_index.create_tables(c)
    smart_odometer.create_tables(c)
    try:
        __import__('smart_fuel').create_tables(c)
    except Exception:
        pass
    return c


def trip(tid, start, km, vehicle='SEAT Leon', origin='gps'):
    return {'id': tid, 'started_ms': start, 'ended_ms': start + 3_600_000, 'distance_m': km * 1000.0,
            'vehicle': vehicle, 'category': 'Privé', 'origin': origin}


def confirm(c, km, time_ms, diff, vehicle='seat_leon'):
    c.execute('INSERT INTO odometer_events(device_id,id,vehicle_key,vehicle_name,time_ms,km,source,ocr_text,'
              'estimated_km,difference_km,received_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
              ('dev', f'{time_ms:036d}', vehicle, 'SEAT Leon', time_ms, km, 'camera', '',
               None if diff is None else km - diff, diff, 'now'))


def leon(c):
    return next(v for v in detail_store.summary(c)['vehicles'] if v['key'] == 'seat_leon')


class GpsOdometerTest(unittest.TestCase):
    def test_base_plus_gps_km_since_confirmation(self):
        c = db()
        base_at = NOW - 10 * DAY
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'vehicles': [], 'trips': [
            trip('before', base_at - DAY, 50.0), trip('after1', base_at + DAY, 12.5),
            trip('after2', base_at + 2 * DAY, 7.5), trip('caddy', base_at + DAY, 99.0, 'VW Caddy'),
            trip('manual', base_at + 3 * DAY, 40.0, origin='manual')]}, 'now')
        confirm(c, 125259.0, base_at, -0.027)
        v = leon(c)
        self.assertEqual(125259.0, v['gps_odometer_base_km'])
        self.assertAlmostEqual(20.0, v['gps_odometer_since_km'], places=3)
        self.assertAlmostEqual(125279.0, v['gps_odometer_km'], places=3)
        self.assertTrue(v['gps_odometer_base_at'].startswith(
            datetime.fromtimestamp(base_at / 1000, timezone.utc).date().isoformat()))

    def test_small_difference_is_reported_not_unknown(self):
        c = db()
        confirm(c, 125259.0, NOW - DAY, -0.027)
        self.assertEqual(0.0, leon(c)['odometer_gps_difference_km'])
        c2 = db()
        confirm(c2, 108728.0, NOW - DAY, 3.0139)
        self.assertEqual(3.0, leon(c2)['odometer_gps_difference_km'])

    def test_difference_unknown_only_without_estimate(self):
        c = db()
        confirm(c, 1000.0, NOW - DAY, None)
        self.assertIsNone(leon(c)['odometer_gps_difference_km'])

    def test_newer_vehicle_reading_is_base(self):
        c = db()
        confirm(c, 1000.0, NOW - 5 * DAY, 0.0)
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'trips': [
            trip('t', NOW - DAY, 3.0)], 'vehicles': [
            {'name': 'SEAT Leon', 'usage': 'Privé', 'odometer_km': 1100.0, 'odometer_at_ms': NOW - 2 * DAY}]}, 'now')
        v = leon(c)
        self.assertEqual(1100.0, v['gps_odometer_base_km'])
        self.assertAlmostEqual(1103.0, v['gps_odometer_km'], places=3)

    def test_no_confirmation_means_no_gps_odometer(self):
        c = db()
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'vehicles': [],
                                          'trips': [trip('t', NOW - DAY, 3.0)]}, 'now')
        self.assertIsNone(leon(c)['gps_odometer_km'])


if __name__ == '__main__':
    unittest.main()
