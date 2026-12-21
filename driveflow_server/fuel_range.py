"""Estimated fuel level and range per vehicle (0.6.13-beta13).

Based on the last *full* fill-up: liters left = tank capacity - liters used since
(km driven since that fill / km per liter) + liters of later partial fills.
km per liter is the average of full-to-full intervals (newest first, up to 5);
without enough data the consumption set in the app is used. Unknown inputs give
None (Home Assistant "unknown"), never 0.
"""
from __future__ import annotations
import math
from datetime import datetime, timezone

MAX_INTERVALS = 5


def _num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        return None
    return float(x)


def is_full(fill: dict) -> bool:
    """Fills from apps before beta68 carry no flag; they were treated as full already."""
    value = fill.get('full', 1)
    return bool(int(value)) if isinstance(value, (bool, int)) else True


def measured_km_per_l(fills: list[dict]):
    """Average km/L over the newest full-to-full intervals; None without one of >= 50 km."""
    rows = sorted((f for f in fills if _num(f.get('odometer_km')) is not None and _num(f.get('liters'))),
                  key=lambda f: (f['time_ms'], f['odometer_km']))
    fulls = [i for i, f in enumerate(rows) if is_full(f)]
    km = liters = 0.0
    used = 0
    for a, b in reversed(list(zip(fulls, fulls[1:]))):
        dist = rows[b]['odometer_km'] - rows[a]['odometer_km']
        fuel = sum(float(rows[i]['liters']) for i in range(a + 1, b + 1))
        if not 20 <= dist <= 2500 or fuel <= 0:
            continue
        km += dist; liters += fuel; used += 1
        if used >= MAX_INTERVALS:
            break
    if km < 50 or liters <= 0:
        return None
    return km / liters


def configured_km_per_l(consumption, unit):
    value = _num(consumption)
    if value is None or value <= 0:
        return None
    return value if unit == 'kml' else 100.0 / value


def estimate(fills: list[dict], capacity, km_since_fn, consumption=None, unit=None) -> dict:
    """km_since_fn(time_ms) gives GPS km driven since that moment (incl. a live trip)."""
    out = {'range_km': None, 'fuel_level_pct': None, 'fuel_level_l': None,
           'range_fill_at': None, 'range_km_since_fill': None, 'range_km_per_l': None,
           'range_consumption_source': None, 'tank_capacity_l': _num(capacity)}
    cap = _num(capacity)
    rows = sorted((f for f in fills if _num(f.get('time_ms')) is not None), key=lambda f: f['time_ms'])
    last_full = next((f for f in reversed(rows) if is_full(f)), None)
    kmpl = measured_km_per_l(rows)
    source = 'gemeten' if kmpl else None
    if kmpl is None:
        kmpl = configured_km_per_l(consumption, unit)
        source = 'ingesteld' if kmpl else None
    if kmpl:
        out['range_km_per_l'] = round(kmpl, 2)
        out['range_consumption_source'] = source
    if last_full is None:
        return out
    out['range_fill_at'] = datetime.fromtimestamp(last_full['time_ms'] / 1000, timezone.utc).isoformat()
    since = max(0.0, float(km_since_fn(int(last_full['time_ms']))))
    out['range_km_since_fill'] = round(since, 1)
    if not cap or cap <= 0 or not kmpl:
        return out
    partial = sum(float(f['liters']) for f in rows if f['time_ms'] > last_full['time_ms'] and not is_full(f))
    left = min(cap, max(0.0, cap - since / kmpl + partial))
    out['fuel_level_l'] = round(left, 1)
    out['fuel_level_pct'] = round(100.0 * left / cap, 1)
    out['range_km'] = round(left * kmpl, 0)
    return out
