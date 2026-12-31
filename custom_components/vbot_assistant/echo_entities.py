"""MQTT profile for VBot Echo, port 8081."""
import json

from homeassistant.components import mqtt
from homeassistant.components.button import ButtonEntity
from homeassistant.components.media_player import MediaPlayerEntity, MediaPlayerEntityFeature as Feature, MediaPlayerState
from homeassistant.components.number import NumberEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import callback
from homeassistant.util import dt

from .availability import MQTTAvailabilityMixin


class EchoEntity(MQTTAvailabilityMixin):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, device, key, name, action=None):
        self._device = device
        self._attr_name = name
        self._attr_unique_id = f"{device}_echo_{key}_{action or ''}"
        self._path = f"{device}/{key}"
        self._action = action

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if self._action is None:
            self.async_on_remove(await mqtt.async_subscribe(
                self.hass, self._path + "/state", self.receive
            ))

    @callback
    def receive(self, msg):
        try:
            self.update_value(msg.payload)
        except (ValueError, TypeError, AttributeError):
            return
        self.async_write_ha_state()

    async def send(self, value, key=None):
        path = f"{self._device}/{key}" if key else self._path
        await mqtt.async_publish(self.hass, path + "/set", str(value), qos=0, retain=False)


class EchoButton(EchoEntity, ButtonEntity):
    async def async_press(self):
        await self.send(self._action)


class EchoSwitch(EchoEntity, SwitchEntity):
    def update_value(self, value):
        if value in ("ON", "OFF"):
            self._attr_is_on = value == "ON"

    async def async_turn_on(self, **kwargs):
        await self.send("ON")

    async def async_turn_off(self, **kwargs):
        await self.send("OFF")


class EchoVolume(EchoEntity, NumberEntity):
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "%"

    def update_value(self, value):
        self._attr_native_value = int(value)

    async def async_set_native_value(self, value):
        await self.send(round(value))


class EchoSensor(EchoEntity, SensorEntity):
    def update_value(self, value):
        self._attr_native_value = value


class EchoPlayer(EchoEntity, MediaPlayerEntity):
    _attr_supported_features = (
        Feature.PLAY | Feature.PAUSE | Feature.STOP | Feature.NEXT_TRACK |
        Feature.PREVIOUS_TRACK | Feature.VOLUME_SET | Feature.VOLUME_STEP
    )

    def update_value(self, value):
        media = json.loads(value)
        self._attr_state = MediaPlayerState(media.get("state", "idle"))
        self._attr_volume_level = int(media.get("volume", 0)) / 100
        self._attr_media_title = media.get("title") or None
        self._attr_media_duration = media.get("duration") or None
        self._attr_media_position = media.get("position")
        self._attr_media_position_updated_at = dt.utcnow()

    async def async_set_volume_level(self, volume):
        await self.send(round(volume * 100), "number/volume")

    async def async_volume_up(self):
        await self.send("UP", "script/volume_control")

    async def async_volume_down(self):
        await self.send("DOWN", "script/volume_control")

    async def async_media_play(self):
        await self.send("PLAY", "script/media_control")

    async def async_media_pause(self):
        await self.send("PAUSE", "script/media_control")

    async def async_media_stop(self):
        await self.send("STOP", "script/media_control")

    async def async_media_next_track(self):
        await self.send("NEXT", "script/media_control")

    async def async_media_previous_track(self):
        await self.send("PREVIOUS", "script/media_control")


def echo_entities(device, platform):
    specs = {
        "button": [(EchoButton, "script/button_control", "Đánh thức", "WAKEUP"),
                   (EchoButton, "script/state_sync", "Đồng bộ trạng thái", "SYNC")],
        "sensor": [(EchoSensor, "sensor/voice_phase", "Trạng thái giọng nói"),
                   (EchoSensor, "sensor/multiroom", "Multiroom")],
        "number": [(EchoVolume, "number/volume", "Âm lượng")],
        "switch": [(EchoSwitch, "switch/mic_on_off", "Microphone"),
                   (EchoSwitch, "switch/conversation_mode", "Hội thoại")],
        "media_player": [(EchoPlayer, "media_player", "Trình phát")],
    }
    return [cls(device, *args) for cls, *args in specs[platform]]
