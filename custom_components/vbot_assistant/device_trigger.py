"""Device automation triggers for VBot Assistant."""

from typing import Any

import voluptuous as vol
from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.const import (
    CONF_DEVICE_ID,
    CONF_DOMAIN,
    CONF_EVENT,
    CONF_PLATFORM,
    CONF_TYPE,
)
from homeassistant.helpers import device_registry as dr

from .const import CONF_DEVICE_TYPE, DEVICE_TYPE_HOST, DEVICE_TYPE_ANDROID, DOMAIN, get_main_registry_device
from .events import EVENT_VBOT

HOST_TRIGGER_TYPES = (
    "wake_word",
    "stt_result",
    "command_received",
    "tts_started",
    "tts_finished",
    "tts_error",
    "tts_cancelled",
    "bluetooth_connected",
    "bluetooth_disconnected",
    "multiroom_joined",
    "multiroom_left",
    "media_started",
    "media_paused",
    "media_stopped",
)

ANDROID_TRIGGER_TYPES = (
    "button_short",
    "button_double",
    "button_triple",
    "button_long",
    "alarm_triggered",
)

TRIGGER_TYPES = HOST_TRIGGER_TYPES + ANDROID_TRIGGER_TYPES

TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend({
    vol.Required(CONF_TYPE): vol.In(TRIGGER_TYPES),
})


async def async_validate_trigger_config(hass, config):
    """Validate a VBot device trigger."""
    return TRIGGER_SCHEMA(config)


async def async_get_triggers(hass, device_id: str) -> list[dict[str, Any]]:
    """Return triggers only for devices owned by this integration."""
    device = get_main_registry_device(dr.async_get(hass), device_id)
    if not device or not any(identifier[0] == DOMAIN for identifier in device.identifiers):
        return []
    entries = {
        entry.entry_id: entry for entry in hass.config_entries.async_entries(DOMAIN)
    }
    matched_types = []
    for entry_id in device.config_entries:
        if entry_id not in entries:
            continue
        dtype = entries[entry_id].data.get(CONF_DEVICE_TYPE, DEVICE_TYPE_HOST)
        if dtype == DEVICE_TYPE_HOST:
            matched_types.extend(HOST_TRIGGER_TYPES)
        elif dtype == DEVICE_TYPE_ANDROID:
            matched_types.extend(ANDROID_TRIGGER_TYPES)
    if not matched_types:
        return []
    return [
        {
            CONF_PLATFORM: "device",
            CONF_DEVICE_ID: device_id,
            CONF_DOMAIN: DOMAIN,
            CONF_TYPE: trigger_type,
        }
        for trigger_type in dict.fromkeys(matched_types)
    ]


async def async_attach_trigger(hass, config, action, trigger_info):
    """Attach a device trigger to the normalized VBot event bus event."""
    event_config = event_trigger.TRIGGER_SCHEMA({
        event_trigger.CONF_PLATFORM: CONF_EVENT,
        event_trigger.CONF_EVENT_TYPE: EVENT_VBOT,
        event_trigger.CONF_EVENT_DATA: {
            CONF_DEVICE_ID: config[CONF_DEVICE_ID],
            CONF_TYPE: config[CONF_TYPE],
        },
    })
    return await event_trigger.async_attach_trigger(
        hass, event_config, action, trigger_info, platform_type="device"
    )
