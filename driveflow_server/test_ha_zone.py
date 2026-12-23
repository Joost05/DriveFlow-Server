"""0.6.13-beta15: HA zone.home for the weekly odometer question."""
import ha_zone


def setup_function():
    ha_zone._cache.update(at=0.0, zone=None)


def test_parse_valid_zone():
    z = ha_zone.parse({'attributes': {'latitude': 52.2, 'longitude': 5.9, 'radius': 120}})
    assert z == {'latitude': 52.2, 'longitude': 5.9, 'radius_m': 120.0}


def test_parse_invalid():
    assert ha_zone.parse({'attributes': {'latitude': 'x', 'longitude': 5.9}}) is None
    assert ha_zone.parse({}) is None
    assert ha_zone.parse({'attributes': {'latitude': 95, 'longitude': 5.9, 'radius': 100}}) is None


def test_cache_and_failure_keep_last_zone():
    z = ha_zone.home_zone(now=1000, fetch=lambda: {'attributes': {'latitude': 52, 'longitude': 6, 'radius': 100}})
    assert z['radius_m'] == 100.0
    assert ha_zone.home_zone(now=1100, fetch=lambda: 1 / 0) == z            # cached
    assert ha_zone.home_zone(now=5000, fetch=lambda: 1 / 0) == z            # error -> last known


def test_without_supervisor_token_none(monkeypatch):
    monkeypatch.delenv('SUPERVISOR_TOKEN', raising=False)
    assert ha_zone.home_zone(now=1) is None


def test_addon_config_requests_ha_api():
    from pathlib import Path
    assert 'homeassistant_api: true' in (Path(__file__).parent / 'config.yaml').read_text()
