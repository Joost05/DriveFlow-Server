"""Estimated fuel level and range (0.6.13-beta13)."""
import sqlite3
import unittest
from datetime import datetime, timezone
import fuel_range
import sync_store
import detail_store
import snapshot_index
import live_trip

NOW = int(datetime.now(timezone.utc).timestamp() * 1000)
DAY = 86_400_000


def fill(t, odo, liters, full=True):
    return {'time_ms': t, 'odometer_km': odo, 'liters': liters, 'full': int(full)}


class EstimateTest(unittest.TestCase):
    def test_measured_average_full_to_full(self):
        rows = [fill(1, 1000, 40), fill(2, 1500, 30), fill(3, 1700, 10, False), fill(4, 2000, 15)]
        # 500 km / 30 L and 500 km / (10+15) L -> 1000 km / 55 L
        self.assertAlmostEqual(1000 / 55, fuel_range.measured_km_per_l(rows), places=6)

    def test_range_from_last_full_fill(self):
        rows = [fill(1, 1000, 40), fill(2, 1600, 40)]          # 15 km/L
        out = fuel_range.estimate(rows, 50, lambda t: 300.0)   # 300 km since -> 20 L used
        self.assertEqual(15.0, out['range_km_per_l'])
        self.assertEqual('gemeten', out['range_consumption_source'])
        self.assertEqual(30.0, out['fuel_level_l'])
        self.assertEqual(60.0, out['fuel_level_pct'])
        self.assertEqual(450.0, out['range_km'])
        self.assertEqual(300.0, out['range_km_since_fill'])

    def test_partial_fill_after_full_adds_liters(self):
        rows = [fill(1, 1000, 40), fill(2, 1600, 40), fill(3, 1800, 10, False)]
        out = fuel_range.estimate(rows, 50, lambda t: 300.0 if t == 2 else 0)
        self.assertEqual(40.0, out['fuel_level_l'])

    def test_configured_consumption_when_not_measured(self):
        out = fuel_range.estimate([fill(1, 1000, 40)], 50, lambda t: 100.0, consumption=5.0, unit='l100km')
        self.assertEqual(20.0, out['range_km_per_l'])
        self.assertEqual('ingesteld', out['range_consumption_source'])
        self.assertEqual(45.0, out['fuel_level_l'])
        out = fuel_range.estimate([fill(1, 1000, 40)], 50, lambda t: 0.0, consumption=16.0, unit='kml')
        self.assertEqual(800.0, out['range_km'])

    def test_unknown_not_zero(self):
        no_full = fuel_range.estimate([fill(1, 1000, 40, False)], 50, lambda t: 0.0, 5.0, 'l100km')
        no_tank = fuel_range.estimate([fill(1, 1000, 40)], None, lambda t: 0.0, 5.0, 'l100km')
        nothing = fuel_range.estimate([], 50, lambda t: 0.0)
        for out in (no_full, no_tank, nothing):
            self.assertIsNone(out['range_km'])
            self.assertIsNone(out['fuel_level_pct'])
            self.assertIsNone(out['fuel_level_l'])
        self.assertIsNotNone(no_tank['range_fill_at'])

    def test_never_below_zero_or_above_tank(self):
        rows = [fill(1, 1000, 40), fill(2, 1600, 40)]
        self.assertEqual(0.0, fuel_range.estimate(rows, 50, lambda t: 5000.0)['fuel_level_l'])
        rows.append(fill(3, 1601, 80, False))
        self.assertEqual(50.0, fuel_range.estimate(rows, 50, lambda t: 0.0)['fuel_level_l'])

    def test_old_fills_without_flag_count_as_full(self):
        self.assertTrue(fuel_range.is_full({'time_ms': 1}))


def db():
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    sync_store.create_tables(c)
    snapshot_index.create_tables(c)
    live_trip.create_tables(c)
    __import__('smart_odometer').create_tables(c)
    __import__('smart_fuel').create_tables(c)
    return c


def leon(c):
    return next(v for v in detail_store.summary(c)['vehicles'] if v['key'] == 'seat_leon')


class SummaryTest(unittest.TestCase):
    def test_range_and_live_trip_in_summary(self):
        c = db()
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'trips': [
            {'id': 't1', 'started_ms': NOW - 2 * DAY + 3_600_000, 'ended_ms': NOW - 2 * DAY + 7_200_000,
             'distance_m': 100_000.0, 'vehicle': 'SEAT Leon', 'category': 'Privé', 'origin': 'gps'}],
            'vehicles': [{'name': 'SEAT Leon', 'usage': 'Privé', 'tank_capacity_l': 50,
                          'fuel_unit': 'kml', 'fuel_consumption': 20}]}, 'now')
        snapshot_index.save_detail_batch(c, 'dev', {'format': 'driveflow-details-v1', 'replace': True, 'fuel': [
            {'id': 1, 'vehicle': 'SEAT Leon', 'time_ms': NOW - 3 * DAY, 'odometer_km': 1000, 'liters': 30,
             'total_eur': 60, 'fuel_type': 'E10', 'note': '', 'full': True},
            {'id': 2, 'vehicle': 'SEAT Leon', 'time_ms': NOW - 2 * DAY, 'odometer_km': 1600, 'liters': 40,
             'total_eur': 80, 'fuel_type': 'E10', 'note': ''}]}, 'now')
        v = leon(c)
        self.assertEqual(50.0, v['tank_capacity_l'])
        self.assertEqual(15.0, v['range_km_per_l'])              # 600 km / 40 L
        self.assertEqual(100.0, v['range_km_since_fill'])
        live_trip.store(c, 'dev', {'format': 'driveflow-live-trip-v1', 'vehicle': 'SEAT Leon', 'trip_id': 'live1',
                                   'started_ms': NOW - 600_000, 'distance_m': 5000.0, 'drive_ms': 540_000,
                                   'road': 'A12', 'place': 'Arnhem'}, NOW)
        v = leon(c)
        self.assertTrue(v['live_trip_active'])
        self.assertEqual('A12', v['live_road'])
        self.assertAlmostEqual(5.0, v['km_today'], places=3)
        self.assertAlmostEqual(9.0, v['minutes_today'], places=3)
        self.assertEqual(105.0, v['range_km_since_fill'])
        # Live trip ended: back to the finished trips only.
        live_trip.store(c, 'dev', {'format': 'driveflow-live-trip-v1', 'vehicle': 'SEAT Leon', 'trip_id': 'live1',
                                   'ended': True}, NOW)
        v = leon(c)
        self.assertFalse(v['live_trip_active'])
        self.assertAlmostEqual(0.0, v['km_today'], places=3)

    def test_stale_or_synced_live_trip_is_ignored(self):
        c = db()
        live_trip.store(c, 'dev', {'format': 'driveflow-live-trip-v1', 'vehicle': 'SEAT Leon', 'trip_id': 'old',
                                   'started_ms': NOW - 3_600_000, 'distance_m': 9000.0, 'drive_ms': 600_000}, NOW - 20 * 60_000)
        self.assertEqual([], live_trip.active(c, NOW))

    def test_live_trip_validation(self):
        c = db()
        with self.assertRaises(ValueError):
            live_trip.store(c, 'dev', {'format': 'driveflow-live-trip-v1', 'vehicle': 'SEAT Leon', 'trip_id': 'x',
                                       'started_ms': NOW, 'distance_m': -1, 'drive_ms': 0}, NOW)

    def test_invalid_full_flag_rejected(self):
        c = db()
        with self.assertRaises(ValueError):
            snapshot_index.save_detail_batch(c, 'dev', {'format': 'driveflow-details-v1', 'fuel': [
                {'id': 1, 'vehicle': 'SEAT Leon', 'time_ms': NOW, 'odometer_km': 1, 'liters': 1,
                 'total_eur': 1, 'fuel_type': '', 'note': '', 'full': 'ja'}]}, 'now')


class ConsumptionTest(unittest.TestCase):
    """DF-08 (beta14): full-to-full consumption, average, trend and history."""

    def test_partial_fill_no_longer_skews_last_consumption(self):
        rows = [fill(1, 1000, 40), fill(2, 1300, 10, False), fill(3, 1600, 26)]
        out = fuel_range.consumption(rows)
        # 600 km on 10 + 26 L = 6.0 L/100 km (before: 26 L / 300 km = 8.67).
        self.assertEqual(6.0, out['fuel_last_consumption_l_100km'])
        self.assertEqual(600.0, out['fuel_last_interval_km'])
        self.assertEqual(36.0, out['fuel_last_interval_liters'])

    def test_last_fill_partial_keeps_last_complete_interval(self):
        rows = [fill(1, 1000, 40), fill(2, 1500, 30), fill(3, 1700, 8, False)]
        self.assertEqual(6.0, fuel_range.consumption(rows)['fuel_last_consumption_l_100km'])

    def test_trend_and_history(self):
        rows = [fill(1, 1000, 40), fill(2, 1500, 30), fill(3, 2000, 30), fill(4, 2500, 27)]
        out = fuel_range.consumption(rows)
        self.assertEqual('zuiniger', out['fuel_consumption_trend'])       # 5.4 vs 6.0
        self.assertEqual(3, len(out['fuel_consumption_history']))
        self.assertEqual(5.4, out['fuel_consumption_history'][0]['l_100km'])
        self.assertAlmostEqual(5.8, out['fuel_avg_l_100km'], places=2)     # 1500 km / 87 L
        rows.append(fill(5, 3000, 33))
        self.assertEqual('minder zuinig', fuel_range.consumption(rows)['fuel_consumption_trend'])

    def test_estimated_odometer_is_marked(self):
        rows = [fill(1, 1000, 40), dict(fill(2, 1500, 30), odometer_estimated=1)]
        out = fuel_range.consumption(rows)
        self.assertTrue(out['fuel_last_interval_estimated'])
        self.assertTrue(out['fuel_consumption_history'][0]['geschat'])

    def test_no_interval_is_unknown(self):
        out = fuel_range.consumption([fill(1, 1000, 40)])
        self.assertIsNone(out['fuel_last_consumption_l_100km'])
        self.assertIsNone(out['fuel_consumption_trend'])
        self.assertEqual([], out['fuel_consumption_history'])


class EcoSummaryTest(unittest.TestCase):
    """DF-09 (beta16): eco score per trip in sync and summary."""

    def test_eco_last_and_weighted_averages(self):
        c = db()
        trips = [
            {'id': 'e1', 'started_ms': NOW - 3_600_000, 'ended_ms': NOW - 3_000_000, 'distance_m': 10_000.0,
             'vehicle': 'SEAT Leon', 'category': 'Privé', 'origin': 'gps',
             'eco': {'score': 8.0, 'hard_accel': 1, 'penalties': {'optrekken': 0.4}}},
            {'id': 'e2', 'started_ms': NOW - 2_000_000, 'ended_ms': NOW - 1_000_000, 'distance_m': 30_000.0,
             'vehicle': 'SEAT Leon', 'category': 'Privé', 'origin': 'gps', 'eco': {'score': 6.0}},
        ]
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'trips': trips, 'vehicles': []}, 'now')
        v = leon(c)
        self.assertEqual(6.0, v['eco_last_score'])
        self.assertEqual(6.5, v['eco_month_avg'])        # (8*10 + 6*30) / 40
        self.assertEqual(2, v['eco_month_trips'])
        # A resend without eco keeps the stored score.
        trips[1].pop('eco')
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'trips': trips, 'vehicles': []}, 'now')
        self.assertEqual(6.0, leon(c)['eco_last_score'])

    def test_invalid_eco_rejected(self):
        c = db()
        with self.assertRaises(ValueError):
            sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'vehicles': [], 'trips': [
                {'id': 'x', 'started_ms': NOW - 2000, 'ended_ms': NOW - 1000, 'distance_m': 1.0,
                 'vehicle': 'SEAT Leon', 'category': 'Privé', 'origin': 'gps', 'eco': {'score': 12}}]}, 'now')


class ObdSummaryTest(unittest.TestCase):
    """DF-10 (beta16): optional OBD-measured liters per trip."""

    def test_obd_last_and_month(self):
        c = db()
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'vehicles': [], 'trips': [
            {'id': 'o1', 'started_ms': NOW - 3_600_000, 'ended_ms': NOW - 3_000_000, 'distance_m': 20_000.0,
             'vehicle': 'SEAT Leon', 'category': 'Privé', 'origin': 'gps', 'obd': {'liters': 1.1, 'source': 'fuel_rate'}},
            {'id': 'o2', 'started_ms': NOW - 2_000_000, 'ended_ms': NOW - 1_000_000, 'distance_m': 30_000.0,
             'vehicle': 'SEAT Leon', 'category': 'Privé', 'origin': 'gps', 'obd': {'liters': 1.8, 'source': 'maf'}}]}, 'now')
        v = leon(c)
        self.assertEqual(1.8, v['obd_last_liters'])
        self.assertEqual(6.0, v['obd_last_l_100km'])
        self.assertEqual('maf', v['obd_last_source'])
        self.assertEqual(2.9, v['obd_month_liters'])
        self.assertEqual(5.8, v['obd_month_l_100km'])

    def test_without_obd_unknown(self):
        c = db()
        sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'vehicles': [], 'trips': [
            {'id': 'n1', 'started_ms': NOW - 3_600_000, 'ended_ms': NOW - 3_000_000, 'distance_m': 20_000.0,
             'vehicle': 'SEAT Leon', 'category': 'Privé', 'origin': 'gps'}]}, 'now')
        self.assertIsNone(leon(c)['obd_last_liters'])

    def test_invalid_obd_rejected(self):
        c = db()
        with self.assertRaises(ValueError):
            sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'vehicles': [], 'trips': [
                {'id': 'x', 'started_ms': NOW - 2000, 'ended_ms': NOW - 1000, 'distance_m': 1.0, 'vehicle': 'SEAT Leon',
                 'category': 'Privé', 'origin': 'gps', 'obd': {'liters': 1, 'source': 'raden'}}]}, 'now')
