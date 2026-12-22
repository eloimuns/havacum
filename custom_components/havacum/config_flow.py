"""Config flow and Options flow for HA Vacuum (100% local Tuya Laser)."""
from __future__ import annotations

import json
import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_DEVICE_ID,
    CONF_LOCAL_KEY,
    CONF_MAPS,
    CONF_PROTOCOL_SUBVERSION,
    CONF_PROTOCOL_VERSION,
    DEFAULT_NAME,
    DEFAULT_PROTOCOL_VERSION,
    DOMAIN,
)
from .protocol import AsyncTuyaClient

_LOGGER = logging.getLogger(__name__)

PROTOCOL_VERSIONS = ["3.3", "3.4", "3.5"]


class HavacumConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle UI configuration flow for HA Vacuum."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            device_id = user_input[CONF_DEVICE_ID].strip()
            local_key = user_input[CONF_LOCAL_KEY].strip()
            version = user_input[CONF_PROTOCOL_VERSION]

            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()

            client = AsyncTuyaClient(host=host, device_id=device_id, local_key=local_key, version=version)
            try:
                await client.connect()
                await client.query_dps()
            except Exception as err:
                _LOGGER.error("Failed to connect locally to %s: %s", host, err)
                errors["base"] = "cannot_connect"
            finally:
                await client.close()

            if not errors:
                return self.async_create_entry(
                    title=user_input[CONF_NAME].strip() or DEFAULT_NAME,
                    data={
                        CONF_NAME: user_input[CONF_NAME].strip() or DEFAULT_NAME,
                        CONF_HOST: host,
                        CONF_DEVICE_ID: device_id,
                        CONF_LOCAL_KEY: local_key,
                        CONF_PROTOCOL_VERSION: version,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_DEVICE_ID): str,
                vol.Required(CONF_LOCAL_KEY): str,
                vol.Required(CONF_PROTOCOL_VERSION, default=DEFAULT_PROTOCOL_VERSION): vol.In(PROTOCOL_VERSIONS),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> HavacumOptionsFlow:
        return HavacumOptionsFlow(config_entry)


class HavacumOptionsFlow(config_entries.OptionsFlow):
    """Configure floors/maps, room names/IDs, and laser protocol version from HA UI."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            raw_json = user_input.get("maps_json", "{}").strip() or "{}"
            try:
                parsed = json.loads(raw_json)
                if not isinstance(parsed, dict):
                    raise ValueError("JSON root must be an object mapping floor names to settings")
                return self.async_create_entry(
                    title="",
                    data={
                        CONF_MAPS: parsed,
                        CONF_PROTOCOL_SUBVERSION: int(user_input[CONF_PROTOCOL_SUBVERSION]),
                    },
                )
            except Exception:
                errors["maps_json"] = "invalid_json"

        current_maps = self._config_entry.options.get(
            CONF_MAPS,
            {
                "Piso abajo": {"map_id": 1, "url": "", "rooms": {"Cocina": 1, "Comedor": 2}},
                "Piso arriba": {"map_id": 2, "url": "", "rooms": {"Dormitorio": 1}},
            },
        )
        current_subver = int(self._config_entry.options.get(CONF_PROTOCOL_SUBVERSION, 1))

        schema = vol.Schema(
            {
                vol.Required(
                    "maps_json",
                    default=json.dumps(current_maps, indent=2, ensure_ascii=False),
                ): str,
                vol.Required(CONF_PROTOCOL_SUBVERSION, default=current_subver): vol.In([0, 1]),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
