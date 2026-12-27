"""Native Home Assistant update entities for VBot."""

from __future__ import annotations

import base64
import asyncio
import json
import logging
import time
import weakref
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.components import mqtt
from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .availability import MQTTAvailabilityMixin, is_vbot_device_online
from .const import DOMAIN, vbot_api_headers, vbot_host_from_url

_LOGGER = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(hours=2)
METADATA_CACHE_TTL = timedelta(hours=12)
_METADATA_STORE = "update_metadata_store"
_UPDATE_ENTITIES = "update_entities"


def get_update_metadata_store(hass: HomeAssistant):
    """Return the integration-wide cached GitHub metadata store."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    return domain_data.setdefault(
        _METADATA_STORE,
        VBotUpdateMetadataStore(async_get_clientsession(hass)),
    )


def _format_release_version(
    release_date: str | None,
    version: str | None,
) -> str | None:
    """Format a release for Home Assistant's update dashboard."""
    normalized_version = str(version or "").strip()
    if len(normalized_version) > 1 and normalized_version[0] in 'vV' and normalized_version[1].isdigit():
        normalized_version = normalized_version[1:]
    if not normalized_version:
        return None
    normalized_date = str(release_date or "").strip()
    from datetime import datetime
    for date_format in ('%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d'):
        try:
            normalized_date = datetime.strptime(normalized_date, date_format).strftime('%d/%m/%Y')
            break
        except ValueError:
            pass
    if normalized_date:
        return f"{normalized_date} - {normalized_version}"
    return normalized_version


async def _async_get_local_release(hass, runtime, description):
    """Read installed metadata from VBot instead of stale retained MQTT."""
    host = vbot_host_from_url(runtime.api_url)
    if not host:
        raise ValueError("VBot API URL does not contain a host")
    folder = "html/" if description.key == "interface" else ""
    url = (
        f"{runtime.client.webui_base_url}/includes/php_ajax/Show_file_path.php?read_file_path"
        f"&file=/home/pi/VBot_Offline/{folder}Version.json"
    )
    timeout = aiohttp.ClientTimeout(total=15, connect=10)
    async with async_get_clientsession(hass).get(
        url, headers=vbot_api_headers(runtime.api_key), timeout=timeout
    ) as response:
        response.raise_for_status()
        payload = await response.json(content_type=None)
    if not isinstance(payload, dict) or payload.get("success") is not True:
        raise ValueError("VBot local release response is invalid")
    release = payload.get("data")
    if isinstance(release, str):
        release = json.loads(release)
    if not isinstance(release, dict):
        raise ValueError("VBot local release metadata is invalid")
    return release


async def async_refresh_vbot_updates(hass: HomeAssistant, device: str, rows=None) -> None:
    """Force all native update entities for one VBot to refresh."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if rows is not None:
        for entity in tuple(domain_data.get(_UPDATE_ENTITIES, {}).get(device, ())):
            entity.apply_releases(rows)
            entity.async_write_ha_state()
        return
    store = domain_data.get(_METADATA_STORE)
    if store is not None:
        store.clear_cache()
    entities = domain_data.setdefault(_UPDATE_ENTITIES, {}).get(device, ())
    await asyncio.gather(
        *(
            entity.async_update_ha_state(force_refresh=True)
            for entity in tuple(entities)
        ),
        return_exceptions=True,
    )


@dataclass(frozen=True, slots=True)
class VBotUpdateDescription:
    """Describe one independently installable VBot component."""

    key: str
    name: str
    icon: str
    installed_topic_suffix: str
    installed_release_date_topic_suffix: str
    github_path: str


UPDATE_DESCRIPTIONS = (
    VBotUpdateDescription(
        key="program",
        name="Cập nhật chương trình VBot",
        icon="mdi:application-import",
        installed_topic_suffix="vbot_program_version",
        installed_release_date_topic_suffix="vbot_program_releaseDate",
        github_path="Version.json",
    ),
    VBotUpdateDescription(
        key="interface",
        name="WebUI",
        icon="mdi:web-sync",
        installed_topic_suffix="vbot_interface_version",
        installed_release_date_topic_suffix="vbot_interface_releaseDate",
        github_path="html/Version.json",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up update entities for one host entry."""
    runtime = entry.runtime_data
    store = get_update_metadata_store(hass)
    # Preserve the program entity ID and retire only this entry's old UI controls.
    registry = er.async_get(hass)
    device = runtime.device_id
    for domain, uid in (("update", f"{device.lower()}_interface_update"),
                        ("button", f"{device}_update_vbot_interface")):
        old = registry.async_get_entity_id(domain, DOMAIN, uid)
        record = registry.async_get(old) if old else None
        if record and record.config_entry_id == entry.entry_id:
            registry.async_remove(old)
    async_add_entities(
        [VBotUpdateEntity(hass, store, device, UPDATE_DESCRIPTIONS[0],
                          runtime.availability_coordinator, runtime)],
        update_before_add=True,
    )


class VBotUpdateMetadataStore:
    """Share GitHub metadata across all configured VBot devices."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def clear_cache(self) -> None:
        """Discard cached GitHub metadata for a manual refresh."""
        self._cache.clear()

    async def async_get(self, description: VBotUpdateDescription) -> dict[str, Any]:
        """Return cached metadata or fetch it once for all entities."""
        cached = self._cache.get(description.key)
        now = time.monotonic()
        if cached and now - cached[0] < METADATA_CACHE_TTL.total_seconds():
            return cached[1]

        lock = self._locks.setdefault(description.key, asyncio.Lock())
        async with lock:
            cached = self._cache.get(description.key)
            now = time.monotonic()
            if cached and now - cached[0] < METADATA_CACHE_TTL.total_seconds():
                return cached[1]
            url = (
                "https://api.github.com/repos/marion001/VBot_Offline/contents/"
                f"{description.github_path}"
            )
            headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "VBot-Update-Entity/1.0",
            }
            timeout = aiohttp.ClientTimeout(total=30, connect=10)
            async with self._session.get(url, headers=headers, timeout=timeout) as response:
                response.raise_for_status()
                payload: dict[str, Any] = await response.json()
            content = base64.b64decode(payload.get("content", ""))
            release = json.loads(content.decode("utf-8"))
            if not isinstance(release, dict):
                raise ValueError("release metadata is not an object")
            self._cache[description.key] = (time.monotonic(), release)
            return release


class VBotUpdateEntity(MQTTAvailabilityMixin, UpdateEntity):
    """Represent one update covering both VBot components."""

    _attr_supported_features = (
        UpdateEntityFeature.INSTALL | UpdateEntityFeature.RELEASE_NOTES
    )
    _attr_should_poll = True

    def __init__(
        self,
        hass: HomeAssistant,
        store: VBotUpdateMetadataStore,
        device: str,
        description: VBotUpdateDescription,
        coordinator,
        runtime,
    ) -> None:
        self._hass = hass
        self._store = store
        self._device = device
        self._description = description
        self._coordinator = coordinator
        self._runtime = runtime
        self._attr_name = f"{description.name} ({device})"
        self._attr_unique_id = f"{device.lower()}_{description.key}_update"
        self._attr_icon = description.icon
        self._attr_title = description.name
        # Update checks require an explicit retained MQTT "online" message.
        self._attr_available = False
        self._attr_installed_version = None
        self._attr_latest_version = None
        self._local = {item.key: {} for item in UPDATE_DESCRIPTIONS}
        self._remote = {}
        self._attr_release_summary = None
        self._release_notes = None
        self._update_status = None
        self._local_refresh_pending = False
        self._local_refresh_task = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        entities = self.hass.data.setdefault(DOMAIN, {}).setdefault(
            _UPDATE_ENTITIES, {}
        ).setdefault(self._device, weakref.WeakSet())
        entities.add(self)
        self.async_on_remove(lambda: entities.discard(self))
        for item in UPDATE_DESCRIPTIONS:
            for suffix, field in ((item.installed_topic_suffix, "version"),
                                  (item.installed_release_date_topic_suffix, "releaseDate")):
                @callback
                def receive(message, key=item.key, name=field):
                    self._local[key][name] = str(message.payload).strip()
                    self._refresh_installed_version()
                    self.async_write_ha_state()
                    self._schedule_local_release_refresh()
                self.async_on_remove(await mqtt.async_subscribe(
                    self._hass, f"{self._device}/sensor/{suffix}/state", receive, qos=1
                ))
        self.async_on_remove(
            self._coordinator.async_add_update_listener(
                self._handle_update_status
            )
        )

    @callback
    def _handle_update_status(self, payload) -> None:
        """Expose backend OTA lifecycle and completion state."""
        target = str(payload.get("target") or "").strip()
        if target and target not in {"program", "interface", "both", "webui"}:
            return
        self._update_status = payload
        progress = payload.get('progress', payload.get('percent'))
        running = payload.get('running') in (True,1,'true','1')
        self._attr_in_progress = running
        if running and type(progress) in (int,float) and 0 < progress <= 100:
            self._attr_in_progress = int(progress) or True
        self.async_write_ha_state()
        if not self._attr_in_progress and str(payload.get("status") or "").lower() in {
            "success", "completed", "complete", "updated",
        }:
            self._schedule_local_release_refresh()

    @property
    def extra_state_attributes(self):
        """Return the latest non-sensitive backend update status."""
        if not self._update_status:
            return None
        return {
            "update_stage": self._update_status.get("stage"),
            "update_rollback": self._update_status.get("rollback"),
            "update_status": self._update_status.get("status"),
            "update_message": self._update_status.get("message"),
            "update_started_at": self._update_status.get("started_at"),
            "update_finished_at": self._update_status.get("finished_at"),
        }

    def _refresh_installed_version(self) -> None:
        # Compare only pairs with known local and remote data. WebUI-only
        # changes must also activate the single native update entity.
        from .update_service import _is_remote_release_different
        installed, latest = [], []
        for item in UPDATE_DESCRIPTIONS:
            local = self._local[item.key]
            remote = self._remote.get(item.key, {})
            lv, rv = local.get("version"), remote.get("version")
            ld = local.get("releaseDate") or local.get("release_date")
            rd = remote.get("releaseDate") or remote.get("release_date")
            if not lv or not rv:
                continue
            current = _format_release_version(ld, lv)
            installed.append(current)
            latest.append(_format_release_version(rd, rv) if
                          _is_remote_release_different(ld, rd, lv, rv) else current)
        def display(parts):
            if not parts:
                return None
            if len(set(parts)) == 1:
                return parts[0]
            return f"VBot {parts[0]} · WebUI {parts[1]}"
        self._attr_installed_version = display(installed)
        self._attr_latest_version = display(latest)

    def apply_releases(self, rows):
        for row in rows:
            key = row["description"].key
            if row.get("local"):
                self._local[key] = row["local"].copy()
            if row.get("remote"):
                self._remote[key] = row["remote"]
        self._refresh_installed_version()
        notes = []
        for item in UPDATE_DESCRIPTIONS:
            release = self._remote.get(item.key, {})
            if release.get("description"):
                label = "VBot" if item.key == "program" else "WebUI"
                notes.append(f"**{label}** {release['description']}")
        self._release_notes = "\n\n".join(notes) or None
        self._attr_release_summary = " · ".join(notes)[:255] or None

    def _schedule_local_release_refresh(self) -> None:
        """Replace retained MQTT metadata with the current Version.json values."""
        if self._local_refresh_pending:
            return
        self._local_refresh_pending = True

        async def refresh_after_retained_messages():
            try:
                await asyncio.sleep(1)
                await self.async_update_ha_state(force_refresh=True)
                if str((getattr(self, '_update_status', None) or {}).get('status') or '').lower() in {'success', 'completed', 'complete', 'updated'}:
                    from .update_service import async_check_device_updates
                    await async_check_device_updates(self._hass, self._device, notify_when_current=False)
            finally:
                self._local_refresh_pending = False
                self._local_refresh_task = None

        self._local_refresh_task = self._hass.async_create_task(refresh_after_retained_messages())

    async def async_will_remove_from_hass(self) -> None:
        task = self._local_refresh_task
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            finally:
                self._local_refresh_task = None
                self._local_refresh_pending = False
        await super().async_will_remove_from_hass()

    async def async_update(self) -> None:
        if not is_vbot_device_online(self._hass, self._device):
            return
        async def fetch(item):
            local, remote = await asyncio.gather(
                _async_get_local_release(self._hass, self._runtime, item),
                self._store.async_get(item), return_exceptions=True)
            return {"description": item, "local": local if isinstance(local, dict) else None,
                    "remote": remote if isinstance(remote, dict) else None}
        self.apply_releases(await asyncio.gather(*(fetch(item) for item in UPDATE_DESCRIPTIONS)))

    def version_is_newer(
        self,
        latest_version: str,
        installed_version: str,
    ) -> bool:
        """Treat any different release metadata as an available update.

        Both values use ``releaseDate - version``. VBot release dates are the
        authoritative build identifiers, so equality is the only state that
        means the installed build is current.
        """
        return str(latest_version).strip() != str(installed_version).strip()

    async def async_install(
        self,
        version: str | None,
        backup: bool,
        **kwargs: Any,
    ) -> None:
        """Ask VBot to install the latest release."""
        await mqtt.async_publish(
            self._hass,
            f"{self._device}/script/system_update/set",
            json.dumps({
                "target": "both",
                **({"backup_before_update": True} if backup else {}),
            }),
            qos=1,
            retain=False,
        )

    async def async_release_notes(self) -> str | None:
        """Return cached release notes."""
        return self._release_notes
