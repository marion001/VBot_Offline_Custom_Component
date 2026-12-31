'''
Code By: Vũ Tuyển
GitHub VBot: https://github.com/marion001/VBot_Offline.git
Facebook Group: https://www.facebook.com/groups/1148385343358824
Facebook: https://www.facebook.com/TWFyaW9uMDAx
Mail: VBot.Assistant@gmail.com
'''

import asyncio
import json
import logging
import aiohttp
import voluptuous as vol
from datetime import datetime, timezone
from urllib.parse import urlsplit
from homeassistant import config_entries
from homeassistant.components import persistent_notification
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector
from .const import (
    DOMAIN, CONF_DEVICE_ID, VBot_URL_API, CONF_API_KEY, CONF_CAPABILITIES, CONF_DEVICE_TYPE,
    DEVICE_TYPE_HOST, DEVICE_TYPE_ANDROID, DEVICE_TYPE_ECHO, DEVICE_TYPE_ESP32,
    CONF_AUTO_UPDATE_URL, CONF_URL_SOURCE, CONF_MDNS_LAST_UPDATE,
    URL_SOURCE_MANUAL, URL_SOURCE_MDNS,
    normalize_vbot_url, vbot_api_headers,
)
from .repairs import create_duplicate_device_issue
_LOGGER = logging.getLogger(__name__)


def _connection_free_options(options):
    """Return behavioral options without duplicated connection credentials."""
    cleaned = dict(options)
    cleaned.pop(VBot_URL_API, None)
    cleaned.pop(CONF_API_KEY, None)
    return cleaned


def _canonical_device_id(device_id: str | None) -> str:
    """Return the case-insensitive identity used to prevent entity collisions."""
    return str(device_id or "").strip().casefold()


def _parse_capabilities(value) -> list[str]:
    """Normalize mDNS/API capability advertisements."""
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                value = json.loads(text)
            except json.JSONDecodeError:
                value = text.split(",")
        else:
            value = text.split(",")
    if not isinstance(value, (list, tuple, set)):
        return []
    return sorted({str(item).strip() for item in value if str(item).strip()})


def _find_device_id_conflict(entries, device_id: str, *, exclude_entry_id=None):
    """Find a previously configured entry with the same MQTT client identity."""
    candidate = _canonical_device_id(device_id)
    if not candidate:
        return None
    return next(
        (
            entry
            for entry in entries
            if entry.entry_id != exclude_entry_id
            and _canonical_device_id(entry.data.get(CONF_DEVICE_ID)) == candidate
        ),
        None,
    )


def _notify_device_id_conflict(hass, requested_id: str, existing_entry) -> None:
    """Tell the user which existing device prevents a duplicate setup."""
    existing_id = str(existing_entry.data.get(CONF_DEVICE_ID, "")).strip()
    persistent_notification.async_create(
        hass,
        title="Trùng MQTT Client ID của VBot",
        message=(
            f"Không thể thêm thiết bị dùng MQTT Client ID `{requested_id}` vì "
            f"thiết bị đã cấu hình **{existing_entry.title}** đang dùng ID "
            f"`{existing_id}`. MQTT Client ID và unique ID của entity được kiểm "
            "tra không phân biệt chữ hoa/chữ thường. Hãy đổi Client ID trên một "
            "trong hai thiết bị trước khi kết nối lại."
        ),
        notification_id=f"vbot_duplicate_device_id_{_canonical_device_id(requested_id)}",
    )
    create_duplicate_device_issue(hass, requested_id, existing_entry.title)

async def _echo_version(hass, discovery_info, device_id, advertised):
    """Older Echo firmware advertised protocol revision 1 as app version."""
    if advertised not in ("", "1", "-1", "N/A"):
        return advertised
    try:
        from ipaddress import ip_address
        addr = ip_address(discovery_info.host)
        if addr.version != 4 or not addr.is_private or addr.is_loopback or addr.is_unspecified or addr.is_link_local:
            return "N/A"
        async with async_get_clientsession(hass).get(
            f"http://{addr}:8081/VBot_Client_Info",
            timeout=aiohttp.ClientTimeout(total=3), allow_redirects=False,
        ) as response:
            if response.status != 200:
                return "N/A"
            info = await response.json(content_type=None)
        if (isinstance(info, dict) and info.get("mqtt_client_name") == device_id
                and "echo" in str(info.get("device", "")).lower()):
            version = info.get("version")
            if isinstance(version, str) and version.strip() not in ("", "1", "-1"):
                return version.strip()
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, AttributeError, TypeError):
        pass
    return "N/A"


async def _async_validate_device(hass, url_api, device_type, device_id, api_key=""):
    """Check the VBot API and return a specific config-flow error key."""
    session = async_get_clientsession(hass)
    timeout = aiohttp.ClientTimeout(total=8, connect=4)
    endpoint = (
        f"{url_api}/VBot_Client_Info"
        if device_type in (DEVICE_TYPE_ANDROID, DEVICE_TYPE_ECHO, DEVICE_TYPE_ESP32)
        else url_api
    )
    try:
        parsed_endpoint = urlsplit(endpoint)
        endpoint_host = parsed_endpoint.hostname or "<host-invalid>"
        try:
            endpoint_port = parsed_endpoint.port
        except ValueError:
            endpoint_port = None
        safe_target = f"{endpoint_host}:{endpoint_port}" if endpoint_port else endpoint_host
        async with session.get(
            endpoint,
            headers=vbot_api_headers(api_key),
            timeout=timeout,
        ) as response:
            if response.status == 401:
                return "invalid_auth"
            if response.status != 200:
                _LOGGER.warning(
                    "VBot API validation at %s returned HTTP %s",
                    safe_target,
                    response.status,
                )
                return "api_http_error"
            try:
                payload = await response.json(content_type=None)
            except (aiohttp.ClientError, ValueError) as error:
                _LOGGER.warning(
                    "VBot API validation at %s returned invalid JSON (%s)",
                    safe_target,
                    type(error).__name__,
                )
                return "invalid_response"
    except asyncio.TimeoutError:
        _LOGGER.warning("VBot API validation timed out at %s", safe_target)
        return "api_timeout"
    except aiohttp.InvalidURL:
        return "invalid_url"
    except aiohttp.ClientError as error:
        _LOGGER.warning(
            "Cannot connect to VBot API at %s (%s)",
            safe_target,
            type(error).__name__,
        )
        return "cannot_connect"

    if not isinstance(payload, dict):
        return "invalid_device"
    if device_type == DEVICE_TYPE_HOST:
        info = payload.get("info")
        if not isinstance(info, dict):
            return "invalid_device"
        project_name = str(info.get("project_name", "")).lower()
        if "vbot offline" not in project_name:
            return "wrong_device_type"
    else:
        actual_device = str(payload.get("device", "")).lower()
        expected = "echo" if device_type == DEVICE_TYPE_ECHO else "phicomm" if device_type == DEVICE_TYPE_ANDROID else "esp32"
        if expected not in actual_device:
            return "wrong_device_type"
    actual_mqtt_client = str(payload.get("mqtt_client_name", "")).strip()
    if not actual_mqtt_client:
        # The public host intro intentionally hides MQTT Client ID. The URL
        # and VBot identity are validated above; retain the user's supplied ID.
        return None if device_type == DEVICE_TYPE_HOST else "invalid_device"
    if actual_mqtt_client != device_id.strip():
        return "wrong_device_id"
    return None

class VBotConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 4

    def __init__(self):
        self.device_id = None

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input:
            self.device_id = user_input[CONF_DEVICE_ID].strip()
            device_type = user_input.get(CONF_DEVICE_TYPE, DEVICE_TYPE_HOST)
            if device_type not in (DEVICE_TYPE_HOST, DEVICE_TYPE_ANDROID, DEVICE_TYPE_ECHO, DEVICE_TYPE_ESP32):
                device_type = DEVICE_TYPE_HOST
            url_api = normalize_vbot_url(user_input[VBot_URL_API], device_type)
            api_key = str(user_input.get(CONF_API_KEY, "")).strip()
            device_name = {
                DEVICE_TYPE_ECHO: "Amazon Echo Dot / Echo 2 Client",
                DEVICE_TYPE_ANDROID: "Phicomm R1 Client",
                DEVICE_TYPE_ESP32: "ESP32 VBot Client",
            }.get(device_type, "VBot Assistant")
            conflict = _find_device_id_conflict(
                self._async_current_entries(), self.device_id
            )
            if conflict is not None:
                _notify_device_id_conflict(self.hass, self.device_id, conflict)
                errors["base"] = "device_id_conflict"
            elif not url_api:
                errors["base"] = "cannot_connect"
            else:
                validation_error = await _async_validate_device(
                    self.hass, url_api, device_type, self.device_id, api_key
                )
                if validation_error:
                    errors["base"] = validation_error
            if not errors:
                uid = _canonical_device_id(self.device_id)
                await self.async_set_unique_id(uid, raise_on_progress=False)
                self._abort_if_unique_id_configured()
                for progress in self._async_in_progress():
                    if progress.get("flow_id") != self.flow_id and (
                        progress.get("context", {}).get("unique_id") == uid
                    ):
                        self.hass.config_entries.flow.async_abort(progress["flow_id"])
            if not errors:
                persistent_notification.async_dismiss(self.hass, notification_id=f"vbot_discovered_{self.device_id}",)
                return self.async_create_entry(
                    title=f"{device_name} {urlsplit(url_api).hostname or url_api} - (Tên Client MQTT: {self.device_id})",
                    data={
                        CONF_DEVICE_ID: self.device_id,
                        VBot_URL_API: url_api,
                        CONF_API_KEY: api_key,
                        CONF_DEVICE_TYPE: device_type,
                    },
                    options={
                        CONF_AUTO_UPDATE_URL: False,
                        CONF_URL_SOURCE: URL_SOURCE_MANUAL,
                    },
                )
        schema = vol.Schema({
            vol.Required(CONF_DEVICE_ID, default="VBot"): str,
            vol.Required(VBot_URL_API, default="192.168.14.113:5002"): str,
            vol.Optional(CONF_API_KEY, default=""): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
            vol.Required(CONF_DEVICE_TYPE, default=DEVICE_TYPE_HOST): vol.In({
                DEVICE_TYPE_HOST: "Loa Chủ VBot",
                DEVICE_TYPE_ECHO: "Amazon Echo Dot / Echo 2 Client",
                DEVICE_TYPE_ANDROID: "Phicomm R1 Client",
                DEVICE_TYPE_ESP32: "ESP32 / ESP32-S3 Client",
            }),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    #Scan VBot mDNS
    async def async_step_zeroconf(self, discovery_info):
        properties = discovery_info.properties or {}
        # MQTT topics use the broker client ID; device_id is the stable hardware mDNS identity.
        device_id = (properties.get("mqtt_client") or properties.get("device_id", "")).strip()
        device_name = (properties.get("name") or "VBot Assistant").strip()
        device_version = (properties.get("version") or "N/A").strip()
        device_type = (properties.get(CONF_DEVICE_TYPE) or DEVICE_TYPE_HOST).strip()
        capabilities = _parse_capabilities(properties.get(CONF_CAPABILITIES, []))
        if device_type not in (DEVICE_TYPE_HOST, DEVICE_TYPE_ANDROID, DEVICE_TYPE_ECHO, DEVICE_TYPE_ESP32):
            device_type = DEVICE_TYPE_HOST
        url_api = normalize_vbot_url(properties.get("url_api", ""), device_type)
        discovered_at = datetime.now(timezone.utc).isoformat()
        if not device_id or not url_api:
            return self.async_abort(reason="invalid_discovery_data")
        self._discovered_device = {
            CONF_DEVICE_ID: device_id,
            VBot_URL_API: url_api,
            CONF_DEVICE_TYPE: device_type,
            CONF_AUTO_UPDATE_URL: True,
            CONF_URL_SOURCE: URL_SOURCE_MDNS,
            CONF_MDNS_LAST_UPDATE: discovered_at,
            CONF_CAPABILITIES: capabilities,
            "name": device_name,
            "version": device_version,
        }
        await self.async_set_unique_id(_canonical_device_id(device_id))
        existing_entry = next(
            (
                entry for entry in self._async_current_entries()
                if _canonical_device_id(entry.unique_id) == _canonical_device_id(device_id)
                or _canonical_device_id(entry.data.get(CONF_DEVICE_ID))
                == _canonical_device_id(device_id)
            ),
            None,
        )
        if existing_entry is not None:
            if str(existing_entry.data.get(CONF_DEVICE_ID, "")).strip() != device_id:
                _notify_device_id_conflict(self.hass, device_id, existing_entry)
            auto_update = existing_entry.options.get(
                CONF_AUTO_UPDATE_URL,
                existing_entry.data.get(
                    CONF_AUTO_UPDATE_URL,
                    existing_entry.data.get(CONF_URL_SOURCE) == URL_SOURCE_MDNS,
                ),
            )
            if auto_update:
                configured_device_type = existing_entry.data.get(
                    CONF_DEVICE_TYPE, device_type
                )
                discovered_url = normalize_vbot_url(url_api, configured_device_type)
                current_url = normalize_vbot_url(
                    existing_entry.data.get(VBot_URL_API, ""),
                    configured_device_type,
                )
                if current_url != discovered_url:
                    validation_error = await _async_validate_device(
                        self.hass,
                        discovered_url,
                        configured_device_type,
                        device_id,
                        str(existing_entry.data.get(CONF_API_KEY, "")).strip(),
                    )
                    if validation_error:
                        persistent_notification.async_create(
                            self.hass,
                            title="VBot không thể tự cập nhật địa chỉ",
                            message=(
                                f"Thiết bị **{device_name}** (`{device_id}`) quảng bá địa chỉ "
                                f"`{discovered_url}`, nhưng xác minh thất bại "
                                f"(`{validation_error}`). Địa chỉ hiện tại `{current_url}` được giữ nguyên."
                            ),
                            notification_id=f"vbot_mdns_validation_failed_{device_id}",
                        )
                        return self.async_abort(reason="already_configured")
            updated_data = {
                **existing_entry.data,
                CONF_CAPABILITIES: capabilities,
                "name": device_name,
                "version": device_version,
            }
            updated_options = {
                **_connection_free_options(existing_entry.options),
                CONF_MDNS_LAST_UPDATE: discovered_at,
            }
            if auto_update and current_url != discovered_url:
                updated_data[VBot_URL_API] = discovered_url
                updated_options[CONF_AUTO_UPDATE_URL] = True
                updated_options[CONF_URL_SOURCE] = URL_SOURCE_MDNS
            self.hass.config_entries.async_update_entry(
                existing_entry, data=updated_data, options=updated_options,
            )
            persistent_notification.async_dismiss(
                self.hass, notification_id=f"vbot_mdns_validation_failed_{device_id}",
            )
            return self.async_abort(reason="already_configured")

        if device_type == DEVICE_TYPE_ECHO:
            device_version = await _echo_version(self.hass, discovery_info, device_id, device_version)
            self._discovered_device["version"] = device_version
        self.context["title_placeholders"] = {"name": device_name,}
        persistent_notification.async_create(
            self.hass,
            title="🔊 Phát hiện VBot Assistant",
            message=(
                f"Đã Tìm Thấy Thiết Bị: **{device_name}**\n\n"
                f"- Tên MQTT Client: `{device_id}`\n\n"
                f"- Địa Chỉ IP:API: `{url_api}`\n\n"
                f"- Phiên bản chương trình: `{device_version}`\n\n"
                f"👉 Vào **Cài đặt → Thiết bị & Dịch vụ → VBot Assistant** để thêm thiết bị này.\n\n"
                f"👉 [Nhấn vào đây để mở Thiết bị & Dịch vụ](/config/integrations)"
            ),
            notification_id=f"vbot_discovered_{device_id}",
        )
        #Nếu muốn button xác nhận
        return self.async_show_form(step_id="confirm", description_placeholders={"name": device_name, "version": device_version, "device": device_id, "host": url_api,},)

        #Tự động thêm khi scan thấy
        #return self.async_create_entry(title=f"{device_name} - {url_api.split(':')[0]} (MQTT: {device_id})", data={CONF_DEVICE_ID: device_id, VBot_URL_API: url_api, "name": device_name, "version": device_version,},)

    async def async_step_confirm(self, user_input=None):
        if user_input is None:
            device_name = (self._discovered_device.get("name") or "VBot Assistant").strip()
            device_version = (self._discovered_device.get("version") or "N/A").strip()
            device_id = self._discovered_device[CONF_DEVICE_ID]
            host = self._discovered_device[VBot_URL_API]
            return self.async_show_form(
                step_id="confirm",
                description_placeholders={
                    "name": device_name,
                    "version": device_version,
                    "device": device_id,
                    "host": host,
                },
            )
        device_id = self._discovered_device[CONF_DEVICE_ID]
        url_api = self._discovered_device[VBot_URL_API]
        device_name = (self._discovered_device.get("name") or "VBot Assistant").strip()
        #device_name = (getattr(self, "_discovered_device", {}).get("name") or "VBot Assistant").strip()
        device_version = (self._discovered_device.get("version") or "N/A").strip()
        await self.async_set_unique_id(_canonical_device_id(device_id))
        self._abort_if_unique_id_configured()
        persistent_notification.async_dismiss(self.hass, notification_id=f"vbot_discovered_{device_id}",)
        return self.async_create_entry(
            title=f"{device_name} - {urlsplit(url_api).hostname or url_api} (MQTT: {device_id})",
            data={
                CONF_DEVICE_ID: device_id,
                VBot_URL_API: url_api,
                CONF_API_KEY: "",
                CONF_DEVICE_TYPE: self._discovered_device[CONF_DEVICE_TYPE],
                CONF_CAPABILITIES: self._discovered_device.get(CONF_CAPABILITIES, []),
                "name": device_name,
                "version": device_version,
            },
            options={
                CONF_AUTO_UPDATE_URL: True,
                CONF_URL_SOURCE: URL_SOURCE_MDNS,
                CONF_MDNS_LAST_UPDATE: self._discovered_device[CONF_MDNS_LAST_UPDATE],
            },
        )

    async def async_step_reconfigure(self, user_input=None):
        """Update connection settings without replacing the config entry."""
        entry = self._get_reconfigure_entry()
        errors = {}
        device_id = entry.data.get(CONF_DEVICE_ID, "")
        device_type = entry.data.get(CONF_DEVICE_TYPE, DEVICE_TYPE_HOST)

        if user_input is not None:
            url_api = normalize_vbot_url(user_input[VBot_URL_API], device_type)
            api_key = str(user_input.get(CONF_API_KEY, "")).strip()
            auto_update = bool(user_input.get(CONF_AUTO_UPDATE_URL, False))
            validation_error = await _async_validate_device(
                self.hass, url_api, device_type, device_id, api_key
            )
            if validation_error:
                errors["base"] = validation_error
            else:
                await self.async_set_unique_id(entry.unique_id or device_id)
                self._abort_if_unique_id_mismatch()
                updates = {
                    VBot_URL_API: url_api,
                    CONF_API_KEY: api_key,
                }
                # The entry update listener performs exactly one reload.
                # Using the reload helper as well causes a double reload and is
                # deprecated by Home Assistant 2026.6+.
                return self.async_update_and_abort(
                    entry,
                    data_updates=updates,
                    options={
                        **_connection_free_options(entry.options),
                        CONF_AUTO_UPDATE_URL: auto_update,
                        CONF_URL_SOURCE: URL_SOURCE_MDNS if auto_update else URL_SOURCE_MANUAL,
                    },
                )

        current_url = entry.data.get(VBot_URL_API, "")
        current_api_key = entry.data.get(CONF_API_KEY, "")
        current_auto_update = entry.options.get(
            CONF_AUTO_UPDATE_URL,
            entry.data.get(CONF_AUTO_UPDATE_URL, False),
        )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema({
                vol.Required(VBot_URL_API, default=current_url): str,
                vol.Optional(CONF_API_KEY, default=current_api_key): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(
                    CONF_AUTO_UPDATE_URL, default=current_auto_update
                ): bool,
            }),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data):
        """Start a credential refresh flow."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        """Validate and replace an expired or invalid API key."""
        entry = self._get_reauth_entry()
        errors = {}
        device_id = entry.data.get(CONF_DEVICE_ID, "")
        device_type = entry.data.get(CONF_DEVICE_TYPE, DEVICE_TYPE_HOST)
        url_api = normalize_vbot_url(
            entry.data.get(VBot_URL_API, ""),
            device_type,
        )

        if user_input is not None:
            api_key = str(user_input.get(CONF_API_KEY, "")).strip()
            validation_error = await _async_validate_device(
                self.hass, url_api, device_type, device_id, api_key
            )
            if validation_error:
                errors["base"] = validation_error
            else:
                await self.async_set_unique_id(entry.unique_id or device_id)
                self._abort_if_unique_id_mismatch()
                return self.async_update_and_abort(
                    entry,
                    data_updates={CONF_API_KEY: api_key},
                    options=_connection_free_options(entry.options),
                )

        current_api_key = entry.data.get(CONF_API_KEY, "")
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({
                vol.Optional(CONF_API_KEY, default=current_api_key): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }),
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        return VBotOptionsFlowHandler(config_entry)

#Giao diện Cấu hình lại
class VBotOptionsFlowHandler(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self._config_entry = config_entry
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            auto_update = bool(user_input.get(CONF_AUTO_UPDATE_URL, False))
            return self.async_create_entry(
                title="",
                data={
                    **_connection_free_options(self._config_entry.options),
                    "assist_timeout": user_input.get("assist_timeout", 120),
                    CONF_AUTO_UPDATE_URL: auto_update,
                    CONF_URL_SOURCE: URL_SOURCE_MDNS if auto_update else URL_SOURCE_MANUAL,
                },
            )
        current_auto_update = self._config_entry.options.get(
            CONF_AUTO_UPDATE_URL,
            self._config_entry.data.get(
                CONF_AUTO_UPDATE_URL,
                self._config_entry.data.get(CONF_URL_SOURCE) == URL_SOURCE_MDNS,
            ),
        )
        schema = vol.Schema({
            vol.Required(CONF_AUTO_UPDATE_URL, default=current_auto_update): bool,
            vol.Optional("assist_timeout", default=self._config_entry.options.get("assist_timeout", 120)):
                vol.All(vol.Coerce(int), vol.Range(min=15, max=180)),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
