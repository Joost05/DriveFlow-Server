"""UI wizard for the DriveFlow local server and API token."""
from __future__ import annotations
from urllib.parse import urlsplit
import asyncio
import voluptuous as vol
from aiohttp import ClientError, ClientTimeout
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .const import DOMAIN, CONF_URL, CONF_TOKEN

class DriveFlowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            url = user_input[CONF_URL].rstrip('/')
            token = user_input[CONF_TOKEN]
            parsed = urlsplit(url)
            if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
                errors['base'] = 'invalid_url'
            else:
                try:
                    session = async_get_clientsession(self.hass)
                    async with session.get(url+'/v1/ha/summary',
                                           headers={'Authorization':f'Bearer {token}'},
                                           timeout=ClientTimeout(total=10)) as response:
                        if response.status == 401:
                            errors['base']='invalid_auth'
                        elif response.status != 200:
                            errors['base']='cannot_connect'
                        else:
                            result = await response.json(content_type=None)
                            if 'vehicles' not in result:
                                errors['base']='cannot_connect'
                except (ClientError,asyncio.TimeoutError,TimeoutError,ValueError):
                    errors['base']='cannot_connect'
                if not errors:
                    await self.async_set_unique_id('driveflow_'+parsed.netloc.lower())
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title='DriveFlow Server',data={CONF_URL:url,CONF_TOKEN:token})
        schema=vol.Schema({
            vol.Required(CONF_URL,default='http://192.168.1.173:8098'):str,
            vol.Required(CONF_TOKEN):str
        })
        return self.async_show_form(step_id='user',data_schema=schema,errors=errors)
