import unittest
from pause_check import evaluate

LAT, LON = 52.400000, 6.000000
D = 0.00001  # ~1.1 m latitude


def way(tags, pts):
    return {'type': 'way', 'tags': tags, 'geometry': [{'lat': a, 'lon': b} for a, b in pts]}


def road(offset_m, name='residential'):
    lat = LAT + offset_m * D / 1.11
    return way({'highway': name}, [(lat, LON - 0.002), (lat, LON + 0.002)])


class PauseCheckTest(unittest.TestCase):
    def test_inside_car_park_is_pause(self):
        lot = way({'amenity': 'parking', 'parking': 'surface', 'name': 'P Station'},
                  [(LAT - 0.0003, LON - 0.0003), (LAT - 0.0003, LON + 0.0003), (LAT + 0.0003, LON + 0.0003),
                   (LAT + 0.0003, LON - 0.0003), (LAT - 0.0003, LON - 0.0003)])
        r = evaluate(LAT, LON, {'elements': [lot, road(5)]})
        self.assertTrue(r['pause']); self.assertEqual('parking', r['reason']); self.assertEqual('P Station', r['place'])

    def test_street_side_bay_next_to_road_is_pause(self):
        bay = way({'amenity': 'parking', 'parking': 'street_side'},
                  [(LAT + 2 * D, LON - 0.0005), (LAT + 2 * D, LON + 0.0005)])
        r = evaluate(LAT, LON, {'elements': [bay, road(5)]})
        self.assertTrue(r['pause']); self.assertEqual('Parkeervak langs de weg', r['type'])

    def test_private_car_park_ignored_and_on_road_no_pause(self):
        lot = {'type': 'node', 'lat': LAT, 'lon': LON, 'tags': {'amenity': 'parking', 'access': 'private'}}
        r = evaluate(LAT, LON, {'elements': [lot, road(4)]})
        self.assertFalse(r['pause']); self.assertEqual('on_road', r['reason'])

    def test_bicycle_parking_is_not_parking(self):
        bike = {'type': 'node', 'lat': LAT, 'lon': LON, 'tags': {'amenity': 'bicycle_parking'}}
        self.assertFalse(evaluate(LAT, LON, {'elements': [bike, road(3)]})['pause'])

    def test_far_from_any_public_road_is_pause(self):
        r = evaluate(LAT, LON, {'elements': [road(40), way({'highway': 'service'}, [(LAT, LON - 1e-4), (LAT, LON + 1e-4)])]})
        self.assertTrue(r['pause']); self.assertEqual('off_road', r['reason'])
        self.assertGreaterEqual(r['nearest_road_m'], 25)

    def test_shoulder_next_to_road_is_not_pause(self):
        self.assertFalse(evaluate(LAT, LON, {'elements': [road(8, 'primary')]})['pause'])


if __name__ == '__main__':
    unittest.main()


class PauseCheckFallbackTest(unittest.TestCase):
    def test_all_overpass_down_uses_geoapify_car_park(self):
        import pause_check
        from unittest import mock
        from urllib.error import URLError
        pause_check._CACHE.clear(); pause_check._LAST = 0; pause_check._OVERPASS_DOWN_UNTIL = 0
        with mock.patch.object(pause_check, 'urlopen', side_effect=URLError('down')), \
             mock.patch('parking_geoapify.search', return_value=[{'name': 'P Verzorgingsplaats', 'type': 'Parkeerterrein', 'distance_m': 110.0}]):
            r = pause_check.check(52.31, 5.95, 'key')
        self.assertTrue(r['pause']); self.assertEqual('geoapify', r['source'])

    def test_everything_down_raises_for_retry(self):
        import pause_check
        from unittest import mock
        from urllib.error import URLError
        pause_check._CACHE.clear(); pause_check._LAST = 0; pause_check._OVERPASS_DOWN_UNTIL = 0
        with mock.patch.object(pause_check, 'urlopen', side_effect=URLError('down')), \
             mock.patch('parking_geoapify.search', side_effect=RuntimeError('x')):
            with self.assertRaises(pause_check.PauseCheckError):
                pause_check.check(52.32, 5.96, 'key')


class GeoapifyStreetDistanceTest(unittest.TestCase):
    def _run(self, street_m):
        import pause_check
        from unittest import mock
        from urllib.error import URLError
        pause_check._CACHE.clear(); pause_check._LAST = 0; pause_check._OVERPASS_DOWN_UNTIL = 0
        with mock.patch.object(pause_check, 'urlopen', side_effect=URLError('down')), \
             mock.patch('parking_geoapify.search', return_value=[]), \
             mock.patch.object(pause_check, '_street_distance_geoapify', return_value=street_m):
            return pause_check.check(52.33 + street_m / 1e5, 5.97, 'key')

    def test_far_from_street_is_off_road_pause(self):
        r = self._run(40.0)
        self.assertTrue(r['pause']); self.assertEqual('off_road', r['reason'])

    def test_close_to_street_is_no_pause(self):
        r = self._run(6.0)
        self.assertFalse(r['pause']); self.assertEqual('geoapify', r['source'])

    def test_overpass_skipped_after_failure(self):
        import pause_check, time
        self._run(40.0)
        self.assertGreater(pause_check._OVERPASS_DOWN_UNTIL, time.monotonic())
