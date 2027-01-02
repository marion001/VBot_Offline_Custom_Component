"""MQTT profile for VBot Echo, port 8081."""
import json
from pathlib import Path
from urllib.parse import urlsplit

from homeassistant.components import mqtt
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.select import SelectEntity
from homeassistant.components.button import ButtonEntity
from homeassistant.components.media_player import MediaPlayerEntity, MediaPlayerEntityFeature as Feature, MediaPlayerState
from homeassistant.components.number import NumberEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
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
    _radio_available = True

    @property
    def available(self):
        return self._radio_available and super().available

    def update_value(self, value):
        if self._path.rsplit("/", 1)[-1] in ("bluetooth_audio", "bluetooth_reconnect", "bluetooth_speaker", "airplay"):
            self._radio_available = value in ("ON", "OFF")
            if not self._radio_available:
                self._attr_is_on = None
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


class EchoEQPreset(EchoChoice):
    """Use the existing bypass switch so Build 31 keeps its last curve."""

    _enabled = None
    _curve = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(await mqtt.async_subscribe(
            self.hass, f"{self._device}/switch/eq_active/state", self.receive_enabled
        ))

        self.async_on_remove(await mqtt.async_subscribe(
            self.hass, self._path + "/options", self.receive_presets
        ))

    @callback
    def receive_presets(self, msg):
        try:
            names = json.loads(msg.payload)
        except (TypeError, ValueError):
            return
        if not isinstance(names, list) or len(names) > 15 or not all(
            isinstance(n, str) and n.startswith("★ ") and 2 < len(n) <= 42 for n in names
        ):
            return
        self._attr_options = [n for n in self._attr_options if not n.startswith("★ ")] + names
        self._show_curve()
        self.async_write_ha_state()

    def _show_curve(self):
        current = self._curve if self._curve in self._attr_options else "custom"
        self._attr_current_option = "Mặc định" if self._enabled is False else current

    @callback
    def receive_enabled(self, msg):
        if msg.payload in ("ON", "OFF"):
            self._enabled = msg.payload == "ON"
            self._show_curve()
            self.async_write_ha_state()

    def update_value(self, value):
        if (value in self._attr_options or value.startswith("★ ")) and value != "Mặc định":
            self._curve = value
            self._show_curve()

    async def async_select_option(self, option):
        if option == "Mặc định":
            await self.send("OFF", "switch/eq_active")
        elif option in self._attr_options:
            await self.send(option)
            if self._enabled is not True:
                await self.send("ON", "switch/eq_active")


class EchoFlag(EchoEntity, BinarySensorEntity):
    def update_value(self, value):
        self._attr_is_on = (value == "ON") if value in ("ON", "OFF") else None


class EchoSensor(EchoEntity, SensorEntity):
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if self._path.endswith("/sensor/multiroom"):
            self.async_on_remove(await mqtt.async_subscribe(
                self.hass, self._path + "/attributes", self._room_attributes
            ))

    @callback
    def _room_attributes(self, msg):
        try:
            data = json.loads(msg.payload)
        except (ValueError, TypeError):
            return
        if not isinstance(data, dict):
            return
        self._attr_extra_state_attributes = {
            key: data[key] for key in ("speakers", "targets", "ready", "sending",
                                        "tx_status", "direct", "receiving") if key in data
        }
        self.async_write_ha_state()

    def __init__(self, device, key, name, unit=None):
        super().__init__(device, key, name)
        self._attr_native_unit_of_measurement = unit

    def update_value(self, value):
        self._attr_native_value = (float(value) if value else None) if self._attr_native_unit_of_measurement else value or None


_ECHO_LOGO = "vbot-assistant://logo.png"


def _echo_artwork(value):
    """Accept public cover hosts only. Never proxy arbitrary MQTT URLs."""
    if not isinstance(value, str) or len(value) > 1500 or not value.isascii():
        return None
    try:
        url = urlsplit(value)
    except ValueError:
        return None
    if url.scheme != "https" or not url.path.startswith("/"):
        return None
    if url.netloc.lower() not in {
        "img.youtube.com", "i.ytimg.com", "i1.ytimg.com", "i2.ytimg.com",
        "i3.ytimg.com", "i4.ytimg.com", "photo-zmp3.zmdcdn.me",
        "photo-resize-zmp3.zmdcdn.me", "photo-zmp3.zadn.vn",
    }:
        return None
    return url.geturl()


class EchoPlayer(EchoEntity, MediaPlayerEntity):
    async def async_browse_media(self, media_content_type=None, media_content_id=None):
        return self.catalog.browse(media_content_id)

    async def async_search_media(self, query):
        return await self.catalog.search(self.hass, query)

    async def async_play_media(self, media_type, media_id, **kwargs):
        if media_type == "vbot_echo_tts":
            text = media_id.strip()
            if not text or len(text.encode()) > 800 or "\0" in text:
                raise HomeAssistantError("Nội dung TTS trống hoặc vượt giới hạn 800 byte.")
            await self.send(text, "script/vbot_tts")
            return
        if media_type == "vbot_echo_list":
            try:
                tracks = json.loads(media_id)
            except (TypeError, ValueError) as err:
                raise HomeAssistantError("Danh sách nhạc không hợp lệ.") from err
            await self.catalog.play_list(self.hass, tracks)
            return
        await self.catalog.play(self.hass, media_id)

    @property
    def media_image_remotely_accessible(self):
        return False

    async def async_get_media_image(self):
        if self._attr_media_image_url == _ECHO_LOGO:
            try:
                read = Path(__file__).with_name("logo.png").read_bytes
                return await self.hass.async_add_executor_job(read), "image/png"
            except OSError:
                return None, None
        return await super().async_get_media_image()

    _attr_media_image_url = None

    _BASE_FEATURES = (
        Feature.PLAY | Feature.PAUSE | Feature.STOP | Feature.NEXT_TRACK |
        Feature.PREVIOUS_TRACK | Feature.VOLUME_SET | Feature.VOLUME_STEP |
        Feature.BROWSE_MEDIA | Feature.SEARCH_MEDIA | Feature.PLAY_MEDIA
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
        self._attr_media_artist = media.get("artist") or None
        self._attr_media_album_name = media.get("album") or None
        self._attr_media_image_url = None
        if self._attr_state in (MediaPlayerState.PLAYING, MediaPlayerState.PAUSED):
            self._attr_media_image_url = (
                _echo_artwork(media.get("cover"))
                or _echo_artwork(media.get("media_image_url"))
                or _ECHO_LOGO
            )
        if media.get("source") == "multiroom":
            self._attr_supported_features = Feature.VOLUME_SET | Feature.VOLUME_STEP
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
        (EchoSwitch, "switch/bluetooth_audio", "Nhận nhạc Bluetooth"),
        (EchoSwitch, "switch/bluetooth_reconnect", "Tự kết nối lại điện thoại"),
        (EchoSwitch, "switch/bluetooth_speaker", "Phát qua loa Bluetooth"),
        (EchoSwitch, "switch/airplay", "Bộ nhận AirPlay 2"),
        (EchoSwitch, "switch/do_not_disturb", "Không làm phiền"),
        (EchoSwitch, "switch/multi_press", "Nhấn nhiều lần"),
        (EchoSwitch, "switch/multiroom", "Nhận âm thanh Multiroom"),
    ]
    specs["switch"].append((EchoSwitch, "switch/eq_active", "VBot Equalizer"))
    specs["number"] += [
        (EchoSetting, "number/eq_" + key, "EQ " + label, -12, 12, "dB")
        for key, label in [
            ("bass_db", "100 Hz"), ("low_mid_db", "250 Hz"), ("mid_db", "630 Hz"),
            ("high_mid_db", "1,6 kHz"), ("treble_db", "4 kHz"), ("air_db", "10 kHz"),
        ]
    ]
    specs["number"] += [
        (EchoSetting, "number/eq_bass_boost", "EQ Bass Boost", 0, 100, "%"),
        (EchoSetting, "number/eq_loudness", "EQ Loudness", 0, 100, "%"),
        (EchoSetting, "number/eq_wet_percent", "Cường độ hiệu ứng EQ", 0, 100, "%"),
        (EchoSetting, "number/eq_preamp_db", "EQ Preamp", -12, 0, "dB"),
        (EchoSetting, "number/rx_gain", "Bù âm lượng Multiroom", 0, 6, "dB"),
        (EchoSetting, "number/rx_delay", "Bù trễ Multiroom", -150, 150, "ms"),
    ]
    specs["select"] = [
        (EchoEQPreset, "select/eq_preset", "EQ Preset", ["Mặc định", "flat", "bass", "voice", "rock", "pop", "jazz", "classical", "custom"]),
        (EchoChoice, "select/audio_output", "Nguồn phát đầu ra", ["echo", "bluetooth"]),
        (EchoChoice, "select/audio_input", "Nguồn phát đầu vào", ["auto", "local", "bluetooth", "multiroom", "airplay"]),
        (EchoChoice, "select/wake_sound", "Âm báo đánh thức", ["off", "on", "auto"]),
        (EchoChoice, "select/stt_language", "Ngôn ngữ Google STT", [
            "vi-VN", "en-US", "en-GB", "ja-JP", "ko-KR", "cmn-Hans-CN", "th-TH",
            "id-ID", "fr-FR", "de-DE", "es-ES", "ru-RU", "it-IT", "pt-BR"]),
    ]
    specs["binary_sensor"] = [
        (EchoFlag, "binary_sensor/" + key, title) for key, title in [
            ("bluetooth_speaker_connected", "Kết nối loa Bluetooth ngoài"),
            ("websocket", "Kết nối VBot Server"), ("listening", "Đang thu âm"),
            ("room_connected", "Đã kết nối phòng"), ("room_playing", "Đang phát Multiroom"),
            ("stt_ready", "Đã có khóa Google STT"), ("tts_ready", "Đã có khóa Google TTS"),
        ]
    ]
    specs["sensor"] += [
        (EchoSensor, "sensor/" + key, title, unit) for key, title, unit in [
            ("gamer", "Liên kết Gamer92000", None),
            ("airplay", "Trạng thái bộ nhận AirPlay 2", None),
            ("audio_source", "Nguồn âm thanh VBot", None),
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
