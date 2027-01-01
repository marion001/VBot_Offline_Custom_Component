"""Echo music catalog over the existing VBot Server WebSocket."""
import asyncio
from ipaddress import IPv4Address
import re
from secrets import token_hex
from urllib.parse import urlsplit

import aiohttp
from homeassistant.components.media_player import BrowseMedia, MediaClass, MediaType, SearchMedia
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

SOURCES = {"zing": "Zing MP3", "youtube": "YouTube", "library": "Thư viện VBot Server"}


def _lan(host):
    ip = IPv4Address(host)
    if not ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified:
        raise ValueError
    return str(ip)


def _folder(key, title, children=None):
    return BrowseMedia(
        title=title, media_class=MediaClass.DIRECTORY, media_content_type=MediaType.MUSIC,
        media_content_id=key, can_play=False, can_expand=True,
        can_search=True, search_media_classes=[MediaClass.MUSIC, MediaClass.TRACK],
        children=children,
    )


class EchoCatalog:
    def __init__(self, url, artwork):
        self.url = url.rstrip("/")
        self.artwork = artwork
        self.tracks = {}
        self.latest = {}
        self.lock = asyncio.Lock()

    def browse(self, source):
        if source in SOURCES:
            children = [row for row in self.latest.get(source, ())
                        if row.media_content_id in self.tracks]
            return _folder(source, SOURCES[source], children)
        return _folder("echo", "Nhạc trên Echo", [_folder(k, t) for k, t in SOURCES.items()])

    async def _server(self, session):
        async with session.get(self.url + "/VBot_Client_Info", allow_redirects=False,
                               timeout=aiohttp.ClientTimeout(total=5)) as resp:
            resp.raise_for_status()
            info = await resp.json(content_type=None)
        if not info.get("websocket_connected"):
            raise HomeAssistantError("Echo chưa kết nối VBot Server.")
        server = info["server"]
        ip = _lan(info["ip"])
        host = urlsplit(self.url).hostname
        if ip != host and not host.endswith(".local"):
            raise HomeAssistantError("Địa chỉ IP của Echo không khớp cấu hình.")
        return f"ws://{_lan(server['host'])}:{int(server['port'])}/echo-media", f"http://{ip}:8081"

    async def _request(self, session, endpoint, body):
        url, origin = endpoint
        async with session.ws_connect(url, origin=origin, max_msg_size=256000) as ws:
            if (await ws.receive_json()).get("echo_media") != 1:
                raise HomeAssistantError("VBot Server chưa hỗ trợ nhạc Echo.")
            if body["action"] == "queue":
                async with session.post(self.url + "/echo_ticket", data="1",
                                        headers={"Origin": self.url, "X-VBot-UI": "1"},
                                        allow_redirects=False, timeout=aiohttp.ClientTimeout(total=6)) as resp:
                    if resp.status == 401:
                        raise HomeAssistantError("WebUI Echo yêu cầu đăng nhập để cấp quyền phát nhạc.")
                    resp.raise_for_status()
                    ticket = (await resp.json(content_type=None))["ticket"]
                if not re.fullmatch("[0-9a-f]{32}", ticket):
                    raise ValueError
                body["ticket"] = ticket
            await ws.send_json(body)
            msg = await ws.receive()
            if msg.type != aiohttp.WSMsgType.TEXT:
                raise HomeAssistantError("VBot Server từ chối yêu cầu. Kiểm tra nguồn nhạc và kết nối Echo.")
            return msg.json()

    async def search(self, hass, query):
        text = query.search_query.strip()
        source = getattr(query, "media_content_id", None)
        if not 1 <= len(text) <= 160 or "://" in text:
            raise HomeAssistantError("Nhập tên bài hoặc ca sĩ, tối đa 160 ký tự.")
        if source and source not in (*SOURCES, "echo"):
            raise HomeAssistantError("Nguồn nhạc không được hỗ trợ.")
        sources = [source] if source in SOURCES else list(SOURCES)
        session = async_get_clientsession(hass)
        try:
            async with asyncio.timeout(40):
                endpoint = await self._server(session)
                replies = await asyncio.gather(*(self._request(session, endpoint,
                    {"action": "search", "source": key, "query": text}) for key in sources),
                    return_exceptions=True)
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as err:
            raise HomeAssistantError("Không kết nối được Echo hoặc VBot Server.") from err
        results = []
        answered = False
        for key, reply in zip(sources, replies):
            if not isinstance(reply, dict) or not isinstance(reply.get("results"), list):
                continue
            answered = True
            start = len(results)
            for row in reply["results"][:20]:
                if not isinstance(row, dict):
                    continue
                title = str(row.get("title") or "").strip()[:160]
                if not title or "://" in title:
                    continue
                item = {"src": key, "query": title, "title": title}
                if key != "library":
                    pattern = r"[\w-]{11}" if key == "youtube" else r"[a-zA-Z0-9]{6,20}"
                    if not re.fullmatch(pattern, str(row.get("id") or ""), re.ASCII):
                        continue
                    item["id"] = str(row["id"])
                cover = self.artwork(row.get("cover"))
                if cover:
                    item["cover"] = cover
                if isinstance(row.get("duration_ms"), int):
                    item["duration_ms"] = row["duration_ms"]
                track = "echo:" + token_hex(16)
                self.tracks[track] = item
                if len(self.tracks) > 200:
                    self.tracks.pop(next(iter(self.tracks)))
                results.append(BrowseMedia(title=f"{title} · {SOURCES[key]}", thumbnail=cover,
                    media_class=MediaClass.TRACK, media_content_type=MediaType.MUSIC,
                    media_content_id=track, can_play=True, can_expand=False))
            self.latest[key] = results[start:]
        if not answered:
            raise HomeAssistantError("Không tìm được nguồn nhạc. Kiểm tra cấu hình VBot Server.")
        return SearchMedia(result=results)

    async def play(self, hass, track):
        if track in SOURCES or track == "echo":
            raise HomeAssistantError("Hãy mở nguồn nhạc, tìm bài rồi chọn bài hát để phát.")
        await self.play_list(hass, [track])

    async def play_list(self, hass, tracks):
        if not isinstance(tracks, list) or not 1 <= len(tracks) <= 50:
            raise HomeAssistantError("Chọn từ 1 đến 50 bài hát.")
        if any(not isinstance(t, str) or t not in self.tracks for t in tracks):
            raise HomeAssistantError("Kết quả đã hết hạn hoặc thuộc loa khác. Hãy tìm lại bài.")
        items = [self.tracks[t] for t in tracks]
        await self.play_items(hass, items)

    async def play_items(self, hass, items, shuffle=False):
        if self.lock.locked():
            raise HomeAssistantError("Echo đang xử lý bài vừa chọn.")
        session = async_get_clientsession(hass)
        try:
            async with self.lock, asyncio.timeout(45):
                endpoint = await self._server(session)
                result = await self._request(session, endpoint, {"action": "queue", "op": "start",
                    "index": 0, "items": items, "repeat": "off", "shuffle": shuffle})
                if not result.get("queue", {}).get("active"):
                    raise HomeAssistantError("Máy chủ chưa xác nhận phát nhạc trên Echo.")
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as err:
            raise HomeAssistantError("Không phát được bài trên Echo. Kiểm tra kết nối và nguồn nhạc.") from err
