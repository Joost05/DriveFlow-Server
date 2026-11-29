"""Pause location check (v0.6.13-beta5).

A standstill while the car stays connected counts as a pause when it is
* on or next to an OpenStreetMap car park (amenity=parking, incl. street-side
  parking bays; bicycle/motorcycle parking are separate OSM amenities), or
* at least OFF_ROAD_MIN_M metres away from every public road (petrol station,
  car-pool area, company yard, driveway, unmapped car park).

Stopping on a shoulder right next to the road is deliberately NOT a pause: at
3-6 m from the road axis GPS cannot tell it apart from a traffic jam.
"""
from __future__ import annotations

import json
import math
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OFF_ROAD_MIN_M = 25.0
PARKING_AREA_MARGIN_M = 20.0   # inside a mapped car-park area, or this close to its outline
PARKING_NODE_MAX_M = 60.0      # car park mapped only as a point
PUBLIC_ROADS = ('motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|road|'
                'motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|busway')
# Several public Overpass instances: the first that answers wins.
ENDPOINTS = ('https://overpass-api.de/api/interpreter',
             'https://overpass.kumi.systems/api/interpreter',
             'https://overpass.private.coffee/api/interpreter')
ENDPOINT = ENDPOINTS[0]
_PUBLIC = frozenset(PUBLIC_ROADS.split('|'))

_LOCK = threading.Lock()
_CACHE: dict[tuple[float, float], tuple[float, dict]] = {}
_LAST = 0.0


class PauseCheckError(Exception):
    def __init__(self, kind: str, status: int | None = None):
        super().__init__(kind)
        self.kind, self.status = kind, status


def _meters(lat1, lon1, lat2, lon2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(min(1.0, max(0.0, a))))


def _local_xy(lat0, lon0, lat, lon):
    x = math.radians(lon - lon0) * 6371000.0 * math.cos(math.radians(lat0))
    y = math.radians(lat - lat0) * 6371000.0
    return x, y


def _segment_distance(px, py, ax, ay, bx, by) -> float:
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _polyline_distance(lat, lon, geometry) -> float:
    pts = [_local_xy(lat, lon, g['lat'], g['lon']) for g in geometry if 'lat' in g and 'lon' in g]
    if not pts:
        return math.inf
    if len(pts) == 1:
        return math.hypot(*pts[0])
    return min(_segment_distance(0.0, 0.0, *pts[i], *pts[i + 1]) for i in range(len(pts) - 1))


def _inside(lat, lon, geometry) -> bool:
    pts = [_local_xy(lat, lon, g['lat'], g['lon']) for g in geometry if 'lat' in g and 'lon' in g]
    if len(pts) < 3:
        return False
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]; xj, yj = pts[j]
        if (yi > 0) != (yj > 0) and 0 < (xj - xi) * (0 - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _kind(tags: dict) -> str:
    return {'multi-storey': 'Parkeergarage', 'underground': 'Parkeergarage', 'street_side': 'Parkeervak langs de weg',
            'lane': 'Parkeervak langs de weg', 'surface': 'Parkeerterrein'}.get(tags.get('parking', ''), 'Parkeerplaats')


def evaluate(lat: float, lon: float, payload: dict) -> dict:
    """Pure decision from an Overpass `out geom` payload (unit tested)."""
    best_parking = None
    nearest_road = math.inf
    for el in payload.get('elements', []):
        tags = el.get('tags') or {}
        if tags.get('amenity') == 'parking':
            if tags.get('access') in ('private', 'no'):
                continue
            if el.get('type') == 'node':
                d = _meters(lat, lon, el['lat'], el['lon'])
                ok = d <= PARKING_NODE_MAX_M
            else:
                geom = el.get('geometry') or []
                d = 0.0 if _inside(lat, lon, geom) else _polyline_distance(lat, lon, geom)
                ok = d <= PARKING_AREA_MARGIN_M
            if ok and (best_parking is None or d < best_parking[0]):
                name = tags.get('name') or _kind(tags)
                best_parking = (d, name[:80], _kind(tags))
        elif tags.get('highway') in _PUBLIC and el.get('type') == 'way':
            nearest_road = min(nearest_road, _polyline_distance(lat, lon, el.get('geometry') or []))
    road = None if not math.isfinite(nearest_road) else round(nearest_road, 1)
    if best_parking is not None:
        return {'pause': True, 'reason': 'parking', 'place': best_parking[1], 'type': best_parking[2],
                'distance_m': round(best_parking[0], 1), 'nearest_road_m': road}
    if road is None or road >= OFF_ROAD_MIN_M:
        return {'pause': True, 'reason': 'off_road', 'place': f'Buiten de weg (≥ {int(OFF_ROAD_MIN_M)} m)',
                'type': 'Buiten de weg', 'distance_m': None, 'nearest_road_m': road}
    return {'pause': False, 'reason': 'on_road', 'place': None, 'type': None, 'distance_m': None, 'nearest_road_m': road}


GEOAPIFY_PARKING_MAX_M = 120.0   # Geoapify gives the car park centre; large lots need margin
_OVERPASS_DOWN_UNTIL = 0.0       # skip Overpass for a while after all mirrors failed


def _street_distance_geoapify(lat: float, lon: float, key: str) -> float | None:
    """Distance (m) to the nearest street via Geoapify reverse geocoding (type=street)."""
    query = urlencode({'lat': f'{lat:.6f}', 'lon': f'{lon:.6f}', 'type': 'street', 'format': 'json',
                       'limit': 1, 'apiKey': key})
    request = Request('https://api.geoapify.com/v1/geocode/reverse?' + query,
                      headers={'User-Agent': 'DriveFlow-Server/0.6.13', 'Accept': 'application/json'})
    with urlopen(request, timeout=10) as response:
        payload = json.loads(response.read(262145))
    results = payload.get('results') or []
    if not results:
        return None
    distance = results[0].get('distance')
    return float(distance) if isinstance(distance, (int, float)) and math.isfinite(distance) else None


def _fallback_geoapify(lat: float, lon: float, geoapify_key: str | None) -> dict:
    """Overpass unreachable: Geoapify car park (parking.cars) nearby, else street distance."""
    if not geoapify_key:
        raise PauseCheckError('NOT_CONFIGURED')
    from parking_geoapify import search as search_parking
    places = search_parking(lat, lon, geoapify_key)
    near = [p for p in places if isinstance(p.get('distance_m'), (int, float)) and p['distance_m'] <= GEOAPIFY_PARKING_MAX_M]
    if near:
        best = min(near, key=lambda p: p['distance_m'])
        return {'pause': True, 'reason': 'parking', 'place': str(best.get('name') or 'Parkeerplaats')[:80],
                'type': best.get('type') or 'Parkeerplaats', 'distance_m': round(float(best['distance_m']), 1),
                'nearest_road_m': None, 'source': 'geoapify'}
    road = _street_distance_geoapify(lat, lon, geoapify_key)
    if road is None or road >= OFF_ROAD_MIN_M:
        return {'pause': True, 'reason': 'off_road', 'place': f'Buiten de weg (≥ {int(OFF_ROAD_MIN_M)} m)',
                'type': 'Buiten de weg', 'distance_m': None,
                'nearest_road_m': None if road is None else round(road, 1), 'source': 'geoapify'}
    return {'pause': False, 'reason': 'on_road', 'place': None, 'type': None, 'distance_m': None,
            'nearest_road_m': round(road, 1), 'source': 'geoapify'}


def check(lat: float, lon: float, geoapify_key: str | None = None) -> dict:
    global _LAST, _OVERPASS_DOWN_UNTIL
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        raise PauseCheckError('INVALID_LOCATION')
    cell = (round(lat, 4), round(lon, 4))  # ~10 m; never stored on disk
    with _LOCK:
        hit = _CACHE.get(cell)
        if hit and time.monotonic() - hit[0] < 600:
            return hit[1]
        if time.monotonic() - _LAST < 2:
            raise PauseCheckError('RATE_LIMIT', 429)
        _LAST = time.monotonic()
    query = (f'[out:json][timeout:15];'
             f'(nwr(around:150,{lat:.6f},{lon:.6f})[amenity=parking];'
             f'way(around:{int(OFF_ROAD_MIN_M) + 5},{lat:.6f},{lon:.6f})[highway~"^({PUBLIC_ROADS})$"];);'
             f'out geom 60;')
    body = urlencode({'data': query}).encode()
    result = None
    last_error = PauseCheckError('NETWORK')
    endpoints = ENDPOINTS if time.monotonic() >= _OVERPASS_DOWN_UNTIL else ()
    for endpoint in endpoints:
        request = Request(endpoint, data=body, headers={
            'User-Agent': 'DriveFlow-Server/0.6.13 (Home Assistant app; pause check)',
            'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded'})
        try:
            with urlopen(request, timeout=8) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise PauseCheckError('INVALID_RESPONSE')
            payload = json.loads(raw)
            if not isinstance(payload, dict) or 'elements' not in payload:
                raise PauseCheckError('INVALID_RESPONSE')
            result = evaluate(lat, lon, payload)
            result['source'] = 'overpass'
            break
        except HTTPError as exc:
            last_error = PauseCheckError('RATE_LIMIT' if exc.code == 429 else 'SERVER', exc.code)
        except (URLError, TimeoutError, OSError):
            last_error = PauseCheckError('NETWORK')
        except PauseCheckError as exc:
            last_error = exc
        except (ValueError, UnicodeError, KeyError, TypeError):
            last_error = PauseCheckError('INVALID_RESPONSE')
    if result is None:
        if endpoints:
            _OVERPASS_DOWN_UNTIL = time.monotonic() + 600
        try:
            result = _fallback_geoapify(lat, lon, geoapify_key)
        except PauseCheckError:
            raise
        except Exception:
            raise last_error from None
    with _LOCK:
        if len(_CACHE) > 200:
            _CACHE.clear()
        _CACHE[cell] = (time.monotonic(), result)
    return result
