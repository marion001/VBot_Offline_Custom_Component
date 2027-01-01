"""MQTT profile for VBot Echo, port 8081."""
import json

from homeassistant.components import mqtt
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.select import SelectEntity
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


class EchoSetting(EchoVolume):
    def __init__(self, device, key, name, low, high, unit):
        super().__init__(device, key, name)
        self._attr_native_min_value = low
        self._attr_native_max_value = high
        self._attr_native_unit_of_measurement = unit


class EchoChoice(EchoEntity, SelectEntity):
    def __init__(self, device, key, name, options):
        super().__init__(device, key, name)
        self._attr_options = options

    def update_value(self, value):
        if value in self._attr_options:
            self._attr_current_option = value

    async def async_select_option(self, option):
        if option in self._attr_options:
            await self.send(option)


class EchoFlag(EchoEntity, BinarySensorEntity):
    def update_value(self, value):
        self._attr_is_on = value == "ON"


class EchoSensor(EchoEntity, SensorEntity):
    def __init__(self, device, key, name, unit=None):
        super().__init__(device, key, name)
        self._attr_native_unit_of_measurement = unit

    def update_value(self, value):
        self._attr_native_value = (float(value) if value else None) if self._attr_native_unit_of_measurement else value or None


class EchoPlayer(EchoEntity, MediaPlayerEntity):
    _BASE_FEATURES = (
        Feature.PLAY | Feature.PAUSE | Feature.STOP | Feature.NEXT_TRACK |
        Feature.PREVIOUS_TRACK | Feature.VOLUME_SET | Feature.VOLUME_STEP
    )

    _attr_supported_features = _BASE_FEATURES

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(await mqtt.async_subscribe(
            self.hass, self._device + "/number/volume/state", self.receive_volume
        ))

    @callback
    def receive_volume(self, msg):
        try:
            volume = int(msg.payload)
        except (TypeError, ValueError):
            return
        if 0 <= volume <= 100:
            self._attr_volume_level = volume / 100
            self.async_write_ha_state()

    async def async_media_seek(self, position):
        await self.send(round(position), "number/seek")

    def update_value(self, value):
        media = json.loads(value)
        self._attr_state = MediaPlayerState(media.get("state", "idle"))
        self._attr_supported_features = self._BASE_FEATURES
        if media.get("seekable"):
            self._attr_supported_features |= Feature.SEEK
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
    specs["button"] += [
        (EchoButton, "script/" + key, title, action)
        for key, title, action in [
            ("volume_control", "Tăng âm lượng", "UP"),
            ("volume_control", "Giảm âm lượng", "DOWN"),
            ("media_control", "Phát tiếp", "RESUME"),
            ("media_control", "Tạm dừng", "PAUSE"),
            ("media_control", "Dừng nhạc", "STOP"),
            ("media_control", "Bài kế tiếp", "NEXT"),
            ("media_control", "Bài trước", "PREVIOUS"),
        ]
    ]
    specs["switch"] += [
        (EchoSwitch, "switch/do_not_disturb", "Không làm phiền"),
        (EchoSwitch, "switch/multi_press", "Nhấn nhiều lần"),
        (EchoSwitch, "switch/multiroom", "Nhận âm thanh Multiroom"),
    ]
    specs["number"] += [
        (EchoSetting, "number/rx_gain", "Bù âm lượng Multiroom", 0, 6, "dB"),
        (EchoSetting, "number/rx_delay", "Bù trễ Multiroom", -150, 150, "ms"),
    ]
    specs["select"] = [
        (EchoChoice, "select/wake_sound", "Âm báo đánh thức", ["off", "on", "auto"]),
        (EchoChoice, "select/stt_language", "Ngôn ngữ Google STT", [
            "vi-VN", "en-US", "en-GB", "ja-JP", "ko-KR", "cmn-Hans-CN", "th-TH",
            "id-ID", "fr-FR", "de-DE", "es-ES", "ru-RU", "it-IT", "pt-BR"]),
    ]
    specs["binary_sensor"] = [
        (EchoFlag, "binary_sensor/" + key, title) for key, title in [
            ("websocket", "Kết nối VBot Server"), ("listening", "Đang thu âm"),
            ("room_connected", "Đã kết nối phòng"), ("room_playing", "Đang phát Multiroom"),
            ("stt_ready", "Đã có khóa Google STT"), ("tts_ready", "Đã có khóa Google TTS"),
        ]
    ]
    specs["sensor"] += [
        (EchoSensor, "sensor/" + key, title, unit) for key, title, unit in [
            ("version", "Phiên bản chương trình", None), ("build", "Bản dựng", None),
            ("ip", "Địa chỉ IP", None), ("mode", "Chế độ sử dụng", None),
            ("temperature", "Nhiệt độ CPU", "°C"),
            ("storage_free", "Dung lượng trống", "MiB"),
            ("uptime", "Thời gian hoạt động", "min"),
            ("stt", "Bộ nhận dạng giọng nói", None), ("tts", "Bộ đọc văn bản", None),
            ("voice", "Giọng Google TTS", None), ("track", "Bài đang phát", None),
            ("room_title", "Bài phát Multiroom", None),
        ]
    ]
    return [cls(device, *args) for cls, *args in specs[platform]]
