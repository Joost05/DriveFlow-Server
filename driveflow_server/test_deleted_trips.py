"""Trips deleted in the app (manual or automatic short-trip discard) leave all totals."""
import unittest
from test_trip_pauses import db, batch
import sync_store
import detail_store


class DeletedTripsTest(unittest.TestCase):
    def test_deleted_trip_and_its_pause_leave_summaries_rows_kept(self):
        c = db()
        sync_store.save_batch(c, 'dev', batch(pause=11 * 60000), 'now')
        self.assertAlmostEqual(11.0, detail_store.summary(c)['totals']['pause_minutes_total'], places=3)
        result = sync_store.save_batch(c, 'dev', {'format': 'driveflow-trip-sync-v1', 'trips': [], 'vehicles': [],
                                                  'deleted_trip_ids': ['t1']}, 'later')
        self.assertEqual(1, result['deleted'])
        s = detail_store.summary(c)
        self.assertEqual(0.0, s['totals']['pause_minutes_total'])
        self.assertEqual(0.0, s['totals']['km_total'])
        self.assertEqual(0, s['totals']['trips_total'])
        self.assertEqual(0.0, sync_store.summary(c)['totals']['km_total'])
        # Non-destructive: the original row is still there.
        self.assertEqual(1, c.execute("SELECT COUNT(*) FROM sync_trips WHERE id='t1'").fetchone()[0])

    def test_older_app_without_field_is_accepted(self):
        c = db()
        self.assertEqual(0, sync_store.save_batch(c, 'dev', batch(), 'now')['deleted'])

    def test_invalid_deleted_ids_rejected(self):
        with self.assertRaises(ValueError):
            sync_store.validate_deleted({'deleted_trip_ids': ['ok', 5]})


if __name__ == '__main__':
    unittest.main()
