"""0.6.14: measured consumption follows the app's unit preference."""
import importlib.util
import pathlib

_PATH = pathlib.Path(__file__).resolve().parents[1] / 'custom_components' / 'driveflow' / 'consumption.py'
_spec = importlib.util.spec_from_file_location('driveflow_consumption', _PATH)
consumption = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(consumption)


def test_kml_preference_gives_km_per_liter():
    assert consumption.unit_for('kml') == 'km/L'
    assert consumption.convert(5.0, 'kml') == 20.0
    assert consumption.convert(6.25, 'kml') == 16.0


def test_l100km_and_empty_keep_l_per_100km():
    for pref in ('l100km', '', None, 'iets anders'):
        assert consumption.unit_for(pref) == 'L/100 km'
        assert consumption.convert(5.678, pref) == 5.68


def test_unknown_or_invalid_values_are_none():
    for raw in (None, 0, -3, 'abc', True, float('nan'), float('inf')):
        assert consumption.convert(raw, 'kml') is None
        assert consumption.convert(raw, 'l100km') is None


def test_sensor_uses_dynamic_unit():
    src = (_PATH.parent / 'sensor.py').read_text(encoding='utf-8')
    assert 'def native_unit_of_measurement' in src
    assert 'consumption.convert(value' in src
