"""Home zone from Home Assistant (0.6.13-beta15).

The app asks for the odometer reading once a week when a trip ends at home. "Home"
is Home Assistant's own zone.home, read through the Supervisor API (requires
homeassistant_api: true). Cached for 10 minutes; None when HA cannot be reached.
"""
from __future__ import annotations
import json
import math
import os
import time
import urllib.request

URL = 'http://supervisor/core/api/states/zone.home'
CACHE_S = 600
_cache: dict = {'at': 0.0, 'zone': None}


def parse(state: dict):
    attrs = (state or {}).get('attributes') or {}
    lat, lon, radius = attrs.get('latitude'), attrs.get('longitude'), attrs.get('radius', 100)
    nums = (lat, lon, radius)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in nums):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180 and 1 <= radius <= 10_000):
        return None
    return {'latitude': float(lat), 'longitude': float(lon), 'radius_m': float(radius)}


def home_zone(now: float | None = None, fetch=None):
    now = time.time() if now is None else now
    if _cache['zone'] is not None and now - _cache['at'] < CACHE_S:
        return _cache['zone']
    token = os.environ.get('SUPERVISOR_TOKEN')
    if fetch is None and not token:
        return None
    try:
        if fetch is not None:
            state = fetch()
        else:
            req = urllib.request.Request(URL, headers={'Authorization': f'Bearer {token}'})
            with urllib.request.urlopen(req, timeout=5) as r:
                state = json.loads(r.read(200_000))
    except Exception:
        return _cache['zone']
    zone = parse(state)
    if zone is not None:
        _cache.update(at=now, zone=zone)
    return zone
