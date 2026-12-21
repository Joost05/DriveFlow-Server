"""0.6.15: range/fuel-level and live sensors in the HA integration have fixed entity ids."""
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / 'custom_components' / 'driveflow' / 'sensor.py').read_text(encoding='utf-8')


def test_new_vehicle_sensors_present_with_fixed_ids():
    for key, slug in (('range_km', 'geschatte_actieradius'), ('fuel_level_pct', 'geschatte_tankinhoud'),
                      ('fuel_level_l', 'geschatte_tankinhoud_liters'), ('live_trip_km', 'huidige_ritafstand'),
                      ('live_road', 'huidige_weg'), ('live_place', 'huidige_plaats')):
        assert f"'{key}'" in SRC and f"'{slug}'" in SRC
    assert "self.entity_id=f'sensor.driveflow_{key}_{FIXED_ENTITY_IDS[metric.key]}'" in SRC


def test_range_attributes():
    for attr in ('laatste_volle_tankbeurt', 'km_sinds_tanken', 'verbruik_km_per_liter', 'tankinhoud_l'):
        assert attr in SRC
