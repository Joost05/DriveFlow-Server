"""Fuel consumption in the unit chosen in the DriveFlow app (0.6.14).

The server always reports the measured consumption in L/100 km. The app's
per-vehicle preference ("fuel_unit") is 'kml' or 'l100km'; with 'kml' the
integration shows km/L (100 / L/100 km). Kept free of Home Assistant imports so
it can be tested on its own.
"""
from __future__ import annotations

L_PER_100KM = 'L/100 km'
KM_PER_L = 'km/L'


def unit_for(fuel_unit: str | None) -> str:
    """Unit of measurement for the app preference; anything but 'kml' is L/100 km."""
    return KM_PER_L if (fuel_unit or '').strip().lower() == 'kml' else L_PER_100KM


def convert(l_per_100km, fuel_unit: str | None):
    """Consumption in the preferred unit; None when unknown or not a positive number."""
    if isinstance(l_per_100km, bool) or not isinstance(l_per_100km, (int, float)):
        return None
    value = float(l_per_100km)
    if value <= 0 or value != value or value in (float('inf'), float('-inf')):
        return None
    if unit_for(fuel_unit) == KM_PER_L:
        return round(100.0 / value, 2)
    return round(value, 2)
