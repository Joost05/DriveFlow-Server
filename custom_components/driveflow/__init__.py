"""DriveFlow HA integration: read-only sensors from local DriveFlow Server."""
from __future__ import annotations
import asyncio
from datetime import timedelta
from aiohttp import ClientError, ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .const import DOMAIN, CONF_URL, CONF_TOKEN

PLATFORMS = ['sensor', 'device_tracker', 'binary_sensor']

class DriveFlowCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, logger=__import__('logging').getLogger(__name__),
                         name='DriveFlow', update_interval=timedelta(seconds=60))
        self.url = entry.data[CONF_URL].rstrip('/') + '/v1/ha/summary'
        self.stats_url = entry.data[CONF_URL].rstrip('/') + '/v1/discovery/statistics'
        self.token = entry.data[CONF_TOKEN]

    async def _async_update_data(self) -> dict:
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(self.url,
                                   headers={'Authorization':f'Bearer {self.token}'},
                                   timeout=ClientTimeout(total=10)) as response:
                if response.status != 200:
                    raise UpdateFailed(f'DriveFlow HTTP {response.status}')
                data = await response.json(content_type=None)
                if not isinstance(data,dict) or 'vehicles' not in data or 'totals' not in data:
                    raise UpdateFailed('DriveFlow antwoord ongeldig')
                # Road Discovery is additive: an older server (or missing
                # catalogue) must not break the existing vehicle sensors.
                data['discovery'] = None
                try:
                    async with session.get(self.stats_url,
                        headers={'Authorization': f'Bearer {self.token}'},
                        timeout=ClientTimeout(total=25)) as stats_response:
                        if stats_response.status == 200:
                            stats = await stats_response.json(content_type=None)
                            if isinstance(stats, dict) and stats.get('ok') is True:
                                data['discovery'] = stats
                except (ClientError, TimeoutError, asyncio.TimeoutError, ValueError):
                    pass
                return data
        except (ClientError,TimeoutError,asyncio.TimeoutError,ValueError) as exc:
            raise UpdateFailed(f'DriveFlow Server niet bereikbaar: {exc.__class__.__name__}') from exc

async def async_setup_entry(hass:HomeAssistant, entry:ConfigEntry) -> bool:
    coordinator = DriveFlowCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    return True

async def async_unload_entry(hass:HomeAssistant,entry:ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry,PLATFORMS)
