"""Manage the speaker's versioned playlist file through the selected Echo entity."""
import asyncio
import secrets

import aiohttp
import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN
from .echo_catalog import SOURCES

COMMAND = DOMAIN + "/echo_playlist"
CONFLICT = "Playlist đã thay đổi trên loa. Hãy làm mới rồi thử lại."


def register_playlists(hass, entry, player):
    data = hass.data.setdefault(DOMAIN, {})
    if COMMAND not in data:
        websocket_api.async_register_command(hass, playlist_command)
        data[COMMAND] = {}
    players = data[COMMAND]
    players[entry.entry_id] = player

    def remove():
        if players.get(entry.entry_id) is player:
            players.pop(entry.entry_id, None)

    entry.async_on_unload(remove)


async def _request(hass, catalog, body=None):
    kwargs = {} if body is None else {"json": body}
    async with async_get_clientsession(hass).request(
        "GET" if body is None else "POST", catalog.url + "/api/playlists",
        headers={"X-VBot-UI": "1", "Origin": catalog.url},
        allow_redirects=False, timeout=aiohttp.ClientTimeout(total=8), **kwargs
    ) as response:
        if response.status == 409:
            raise HomeAssistantError(CONFLICT)
        if response.status in (401, 403, 404):
            raise HomeAssistantError("Kiểm tra phiên bản Echo hỗ trợ Playlist và quyền truy cập LAN.")
        if response.status != 200:
            raise HomeAssistantError(f"Echo trả về HTTP {response.status}.")
        obj = await response.json(content_type=None)
    if not isinstance(obj, dict):
        raise ValueError
    return obj


def check_book(book):
    lists = book.get("lists")
    if type(book.get("rev")) is not int or not isinstance(lists, list) or len(lists) > 20:
        raise ValueError
    for pl in lists:
        if not isinstance(pl, dict) or not isinstance(pl.get("name"), str):
            raise ValueError
        if not isinstance(pl.get("items"), list) or len(pl["items"]) > 50:
            raise ValueError
        for item in pl["items"]:
            if (not isinstance(item, dict) or item.get("src") not in (*SOURCES, "local")
                    or not all(isinstance(item.get(k), str) and item[k] for k in ("title", "query"))):
                raise ValueError
    return lists


async def handle(hass, catalog, msg):
    book = await _request(hass, catalog)
    lists = check_book(book)
    op = msg["op"]
    if op == "read":
        return book
    if msg.get("rev") != book["rev"]:
        raise HomeAssistantError(CONFLICT)
    idx = msg.get("index", -1)
    if op != "create" and not 0 <= idx < len(lists):
        raise HomeAssistantError("Hãy chọn playlist.")
    if op in ("create", "rename"):
        name = msg.get("name", "").strip()
        if not 1 <= len(name) <= 60:
            raise HomeAssistantError("Tên playlist cần từ 1 đến 60 ký tự.")
        if any(pl["name"].casefold() == name.casefold() for i, pl in enumerate(lists)
               if op == "create" or i != idx):
            raise HomeAssistantError("Tên playlist đã có.")
        if op == "create":
            if len(lists) >= 20:
                raise HomeAssistantError("Đã đủ 20 playlist.")
            lists.append({"name": name, "items": []})
            idx = len(lists) - 1
        else:
            lists[idx]["name"] = name
    elif op == "delete":
        lists.pop(idx)
    else:
        items = lists[idx]["items"]
        if op == "add":
            item = catalog.tracks.get(msg.get("track"))
            if not item:
                raise HomeAssistantError("Hãy tìm lại bài hát trên đúng loa.")
            if len(items) >= 50:
                raise HomeAssistantError("Playlist đã đủ 50 bài.")
            if any(x["src"] == item["src"] and (x.get("id") or x["query"]) ==
                   (item.get("id") or item["query"]) for x in items):
                raise HomeAssistantError("Bài hát đã có trong playlist.")
            items.append(dict(item))
        elif op in ("play", "shuffle"):
            if not items:
                raise HomeAssistantError("Playlist trống.")
            if any(x["src"] == "local" for x in items):
                raise HomeAssistantError("Playlist có tệp nội bộ. Mở tab Nhạc trên Echo để phát cả danh sách.")
            if op == "shuffle":
                items = items.copy()
                secrets.SystemRandom().shuffle(items)
            await catalog.play_items(hass, items, op == "shuffle")
            return book
        else:
            pos = msg.get("pos", -1)
            if not 0 <= pos < len(items):
                raise HomeAssistantError("Hãy chọn bài hát.")
            if op == "remove":
                items.pop(pos)
            elif op in ("up", "down"):
                dest = pos + (1 if op == "down" else -1)
                if not 0 <= dest < len(items):
                    raise HomeAssistantError("Không thể di chuyển bài này.")
                items.insert(dest, items.pop(pos))
            else:
                raise ValueError
    book["rev"] += 1
    if not (await _request(hass, catalog, book)).get("success"):
        raise HomeAssistantError("Echo chưa xác nhận lưu playlist.")
    return {**book, "selected": idx}


@websocket_api.websocket_command({
    vol.Required("type"): COMMAND,
    vol.Required("entity_id"): str,
    vol.Required("op"): vol.In(("read", "create", "rename", "delete", "add", "remove",
                                "up", "down", "play", "shuffle")),
    vol.Optional("rev"): int, vol.Optional("index"): int, vol.Optional("pos"): int,
    vol.Optional("name"): str, vol.Optional("track"): str,
})
@websocket_api.async_response
async def playlist_command(hass, connection, msg):
    entity = msg["entity_id"]
    permissions = connection.user.permissions
    if not permissions.check_entity(entity, POLICY_READ) or (
        msg["op"] != "read" and not permissions.check_entity(entity, POLICY_CONTROL)
    ):
        connection.send_error(msg["id"], "unauthorized", "Không có quyền truy cập loa.")
        return
    player = next((p for p in hass.data[DOMAIN][COMMAND].values() if p.entity_id == entity), None)
    if player is None:
        connection.send_error(msg["id"], "not_found", "Không tìm thấy loa Echo.")
        return
    try:
        result = await handle(hass, player.catalog, msg)
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "echo_error", str(err))
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError, TypeError):
        connection.send_error(msg["id"], "echo_error", "Không đọc được playlist trên Echo.")
    else:
        connection.send_result(msg["id"], result)
