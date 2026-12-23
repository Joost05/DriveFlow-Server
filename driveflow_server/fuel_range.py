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


def intervals(fills: list[dict]) -> list[dict]:
    """Full-to-full intervals, oldest first (DF-08). Liters = every fill after the
    previous full one up to and including this full one; distance from the odometer
    readings entered with the fills. `estimated` marks an interval whose odometer
    reading at either end was the GPS estimate instead of the real counter (DF-11)."""
    rows = sorted((f for f in fills if _num(f.get('odometer_km')) is not None and _num(f.get('liters'))),
                  key=lambda f: (f['time_ms'], f['odometer_km']))
    fulls = [i for i, f in enumerate(rows) if is_full(f)]
    out = []
    for a, b in zip(fulls, fulls[1:]):
        dist = rows[b]['odometer_km'] - rows[a]['odometer_km']
        fuel = sum(float(rows[i]['liters']) for i in range(a + 1, b + 1))
        if not 20 <= dist <= 2500 or fuel <= 0:
            continue
        out.append({'time_ms': int(rows[b]['time_ms']), 'km': round(dist, 1), 'liters': round(fuel, 2),
                    'l_100km': round(100.0 * fuel / dist, 2),
                    'estimated': bool(rows[a].get('odometer_estimated')) or bool(rows[b].get('odometer_estimated'))})
    return out


def measured_km_per_l(fills: list[dict]):
    """Average km/L over the newest full-to-full intervals; None without one of >= 50 km."""
    km = liters = 0.0
    for iv in list(reversed(intervals(fills)))[:MAX_INTERVALS]:
        km += iv['km']; liters += iv['liters']
    if km < 50 or liters <= 0:
        return None
    return km / liters


def consumption(fills: list[dict]) -> dict:
    """DF-08: latest full-to-full consumption, average, trend and history (newest first)."""
    ivs = intervals(fills)
    out = {'fuel_last_consumption_l_100km': None, 'fuel_avg_l_100km': None, 'fuel_consumption_trend': None,
           'fuel_consumption_history': [], 'fuel_last_interval_km': None, 'fuel_last_interval_liters': None,
           'fuel_last_interval_estimated': None}
    if not ivs:
        return out
    last = ivs[-1]
    out.update(fuel_last_consumption_l_100km=last['l_100km'], fuel_last_interval_km=last['km'],
               fuel_last_interval_liters=last['liters'], fuel_last_interval_estimated=last['estimated'])
    kmpl = measured_km_per_l(fills)
    if kmpl:
        out['fuel_avg_l_100km'] = round(100.0 / kmpl, 2)
    previous = ivs[-6:-1]
    if previous:
        base = 100.0 * sum(i['liters'] for i in previous) / sum(i['km'] for i in previous)
        change = (last['l_100km'] - base) / base * 100.0
        out['fuel_consumption_trend'] = 'zuiniger' if change <= -3 else 'minder zuinig' if change >= 3 else 'gelijk'
    out['fuel_consumption_history'] = [
        {'datum': datetime.fromtimestamp(i['time_ms'] / 1000, timezone.utc).date().isoformat(),
         'km': i['km'], 'liters': i['liters'], 'l_100km': i['l_100km'], 'geschat': i['estimated']}
        for i in reversed(ivs[-10:])]
    return out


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
