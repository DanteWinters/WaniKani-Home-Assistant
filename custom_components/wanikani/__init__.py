"""WaniKani: your level, lessons, reviews and a kanji of the day."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType

from .api import WaniKaniClient
from .const import CARD_URL, CONF_API_TOKEN, DOMAIN, SERVICE_REFRESH, VERSION
from .coordinator import WaniKaniCoordinator

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type WaniKaniConfigEntry = ConfigEntry[WaniKaniCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the refresh service and the dashboard card."""

    async def _refresh(call: ServiceCall) -> None:
        for entry in hass.config_entries.async_entries(DOMAIN):
            if entry.state is ConfigEntryState.LOADED:
                await entry.runtime_data.async_request_refresh()

    hass.services.async_register(DOMAIN, SERVICE_REFRESH, _refresh)

    # Serve and auto-load the card, so no dashboard resource is needed.
    card_file = Path(__file__).parent / "www" / "wanikani-kanji-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card_file), True)])
    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: WaniKaniConfigEntry) -> bool:
    client = WaniKaniClient(async_get_clientsession(hass), entry.data[CONF_API_TOKEN])
    coordinator = WaniKaniCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    # New kanji of the day just after midnight, instead of up to 15 minutes later.
    async def _midnight(now) -> None:
        await coordinator.async_request_refresh()

    entry.async_on_unload(async_track_time_change(hass, _midnight, hour=0, minute=0, second=5))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WaniKaniConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
