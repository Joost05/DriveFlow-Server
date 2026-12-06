"""Live Road Discovery status from the app (0.6.13-beta10)."""
import sqlite3
import unittest
import discovery_live


def payload(**extra):
    p = {'format': 'driveflow-discovery-live-v1', 'current_road': 'A28', 'current_place': 'Heerde',
         'achievements_unlocked': 40, 'achievements_total': 90, 'last_achievement': 'Knooppuntspotter',
         'daily_goals_date': '2026-12-06', 'daily_goals_streak': 2,
         'daily_goals': [{'name': '30 km N-weg', 'difficulty': 'medium', 'progress': 50, 'done': False},
                         {'name': 'Mix & match', 'difficulty': 'easy', 'progress': 100, 'done': True}],
         'last_discovery': 'A28 +1,3 km', 'last_discovery_at': '2026-12-06T10:00:00+00:00',
         'junctions_discovered': 4, 'landmarks_discovered': 1}
    p.update(extra)
    return p


class DiscoveryLiveTest(unittest.TestCase):
    def db(self):
        c = sqlite3.connect(':memory:')
        return c

    def test_empty_until_reported(self):
        self.assertEqual({}, discovery_live.snapshot(self.db()))

    def test_store_and_snapshot_keeps_newest(self):
        c = self.db()
        discovery_live.store(c, 'device-123456', payload(), 'now1')
        discovery_live.store(c, 'device-123456', payload(current_road='N50'), 'now2')
        s = discovery_live.snapshot(c)
        self.assertEqual('N50', s['live_current_road'])
        self.assertEqual('Heerde', s['live_current_place'])
        self.assertEqual(1, s['live_daily_goals_completed'])
        self.assertEqual(2, s['live_daily_goals_total'])
        self.assertEqual('now2', s['live_received_at'])
        self.assertEqual(1, c.execute('SELECT COUNT(*) FROM discovery_live').fetchone()[0])

    def test_rejects_bad_input(self):
        c = self.db()
        for bad in (payload(format='x'), payload(current_road='A' * 200),
                    payload(daily_goals=[{}] * 6), payload(achievements_unlocked=-1),
                    payload(achievements_total=True)):
            with self.assertRaises(ValueError):
                discovery_live.store(c, 'device-123456', bad, 'now')

    def test_empty_road_is_none(self):
        c = self.db()
        discovery_live.store(c, 'device-123456', payload(current_road='  '), 'now')
        self.assertIsNone(discovery_live.snapshot(c)['live_current_road'])


if __name__ == '__main__':
    unittest.main()
