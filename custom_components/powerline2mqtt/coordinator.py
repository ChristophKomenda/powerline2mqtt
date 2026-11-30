"""Poll the optional local aggregation service."""
import asyncio
import json
from datetime import timedelta
import aiohttp
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
import logging
from .aggregate_data import LIMIT, summarize

_LOGGER = logging.getLogger(__name__)


async def fetch_summary(hass, url):
    session = async_get_clientsession(hass)
    async with asyncio.timeout(10):
        async with session.get(url, allow_redirects=False) as response:
            if response.status != 200:
                raise ValueError('Aggregate API returned non-200 status')
            raw = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                raw.extend(chunk)
                if len(raw) > LIMIT:
                    raise ValueError('Aggregate response too large')
            return summarize(json.loads(raw))


class AggregateCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, _LOGGER, name='Powerline2MQTT aggregate',
                         config_entry=entry, update_interval=timedelta(seconds=30))
        self.url = entry.data['aggregate_url']

    async def _async_update_data(self):
        try:
            return await fetch_summary(self.hass, self.url)
        except (aiohttp.ClientError, TimeoutError, ValueError, RecursionError, OSError) as exc:
            raise UpdateFailed(f'Aggregate API unavailable ({type(exc).__name__})') from exc
