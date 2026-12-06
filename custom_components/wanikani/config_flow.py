"""Config flow: paste a WaniKani API token. Reauth asks for a new one if it stops working."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WaniKaniAuthError, WaniKaniClient, WaniKaniError
from .const import CONF_API_TOKEN, DOMAIN, LOGGER

TOKEN_SCHEMA = vol.Schema({
    vol.Required(CONF_API_TOKEN): selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
    )
})


class WaniKaniConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _check(self, token: str) -> tuple[dict[str, Any] | None, dict[str, str]]:
        """Return (user, errors)."""
        client = WaniKaniClient(async_get_clientsession(self.hass), token)
        try:
            return await client.user(), {}
        except WaniKaniAuthError:
            return None, {"base": "invalid_auth"}
        except WaniKaniError as err:
            LOGGER.debug("WaniKani check failed: %s", err)
            return None, {"base": "cannot_connect"}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_API_TOKEN].strip()
            user, errors = await self._check(token)
            if user:
                await self.async_set_unique_id(user["id"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user.get("username") or "WaniKani",
                    data={CONF_API_TOKEN: token},
                )
        return self.async_show_form(step_id="user", data_schema=TOKEN_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_API_TOKEN].strip()
            user, errors = await self._check(token)
            if user:
                await self.async_set_unique_id(user["id"])
                self._abort_if_unique_id_mismatch(reason="wrong_account")
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(), data_updates={CONF_API_TOKEN: token}
                )
        return self.async_show_form(step_id="reauth_confirm", data_schema=TOKEN_SCHEMA, errors=errors)
