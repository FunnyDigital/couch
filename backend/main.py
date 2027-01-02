import asyncio
import os
import re
import time
import uuid
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from livekit import api

try:
    from . import jellyfin, movies
    from .rooms import RoomManager
except ImportError:
    import movies
    import jellyfin
    from rooms import RoomManager

manager = RoomManager(movies.DATA_DIR)
uploads = {}


async def purge_stale_uploads():
    while True:
        now = time.time()
        stale = [k for k, u in uploads.items() if now - u["started"] > 6 * 3600]
        for k in stale:
            up = uploads.pop(k, None)
            if up:
                up["tmp"].unlink(missing_ok=True)
        await asyncio.sleep(1800)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(purge_stale_uploads())
    yield
    task.cancel()


app = FastAPI(title="Couch")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


@app.middleware("http")
async def revalidate_app_shell(request: Request, call_next):
    response = await call_next(request)
    if request.url.path in ("/", "/index.html"):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response


@app.post("/api/room")
async def create_room():
    return {"code": manager.create()}


@app.post("/api/room/{code}/livekit-token")
async def create_livekit_token(code: str, member_id: str = Body(embed=True)):
    livekit_url = os.environ.get("LIVEKIT_URL", "").strip()
    api_key = os.environ.get("LIVEKIT_API_KEY", "").strip()
    api_secret = os.environ.get("LIVEKIT_API_SECRET", "").strip()
    if not livekit_url.startswith(("ws://", "wss://")) or not api_key or not api_secret:
        raise HTTPException(503, "LiveKit is not configured on this server")

    code = code.upper()
    room = manager.get(code)
    if not room:
        raise HTTPException(404, "Room not found")
    member = room["members"].get(member_id)
    if not member:
        raise HTTPException(403, "Join the Couch room before requesting a video token")

    token = (
        api.AccessToken(api_key, api_secret)
        .with_identity(member["id"])
        .with_ttl(timedelta(hours=6))
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=code,
                can_publish=True,
                can_subscribe=True,
                can_publish_data=False,
            )
        )
        .to_jwt()
    )
    return {"url": livekit_url, "token": token}


@app.get("/api/room/{code}/movies")
async def get_movies(code: str):
    return {"movies": movies.list_movies(code)}


@app.get("/api/room/{code}/movies/{name}")
async def stream_movie(code: str, name: str, request: Request):
    path = movies.movie_path(code, name)
    if not path:
        raise HTTPException(404, "Movie not found")
    size = path.stat().st_size
    ctype = movies.content_type(name)

    def reader(start, end):
        def gen():
            with open(path, "rb") as f:
                f.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    block = f.read(min(1024 * 1024, remaining))
                    if not block:
                        break
                    remaining -= len(block)
                    yield block
        return gen()

    rng = request.headers.get("range")
    if rng:
        m = re.match(r"bytes=(\d*)-(\d*)", rng)
        if m:
            start = int(m.group(1) or 0)
            end = int(m.group(2)) if m.group(2) else size - 1
            end = min(end, size - 1)
            if start > end:
                return JSONResponse({"error": "bad range"}, status_code=416)
            return StreamingResponse(
                reader(start, end),
                status_code=206,
                headers={
                    "Content-Range": f"bytes {start}-{end}/{size}",
                    "Accept-Ranges": "bytes",
                    "Content-Length": str(end - start + 1),
                    "Content-Type": ctype,
                },
            )
    return StreamingResponse(
        reader(0, size - 1),
        headers={
            "Accept-Ranges": "bytes",
            "Content-Length": str(size),
            "Content-Type": ctype,
        },
    )


@app.get("/api/jellyfin/status")
async def jellyfin_status():
    return {"configured": jellyfin.configured()}


@app.get("/api/jellyfin/items")
async def jellyfin_items(search: str = "", start: int = 0, limit: int = 100):
    if start < 0 or not 1 <= limit <= 100:
        raise HTTPException(400, "Invalid Jellyfin page")
    return await asyncio.to_thread(jellyfin.list_items, search, start, limit)


@app.get("/api/jellyfin/items/{item_id}")
async def jellyfin_item(item_id: str):
    return await asyncio.to_thread(jellyfin.get_item, item_id)


@app.get("/api/jellyfin/items/{item_id}/stream")
async def stream_jellyfin_item(item_id: str, request: Request):
    upstream = await asyncio.to_thread(
        jellyfin.open_stream,
        item_id,
        request.headers.get("range"),
    )

    def body():
        try:
            while True:
                block = upstream.read(1024 * 1024)
                if not block:
                    break
                yield block
        finally:
            upstream.close()

    headers = {
        key: upstream.headers[key]
        for key in ("Content-Length", "Content-Range", "Accept-Ranges", "Last-Modified", "ETag")
        if upstream.headers.get(key)
    }
    headers.setdefault("Accept-Ranges", "bytes")
    return StreamingResponse(
        body(),
        status_code=getattr(upstream, "status", getattr(upstream, "code", 200)),
        headers=headers,
        media_type=upstream.headers.get("Content-Type", "application/octet-stream"),
    )


@app.delete("/api/room/{code}/movies/{name}")
async def delete_movie(code: str, name: str):
    path = movies.movie_path(code, name)
    if not path:
        raise HTTPException(404, "Movie not found")
    path.unlink()
    room = manager.get(code)
    if room:
        await manager.broadcast(room, {"type": "movie_removed", "name": path.name})
    return {"ok": True}


@app.delete("/api/room/{code}/uploads/{uid}")
async def cancel_upload(code: str, uid: str):
    up = uploads.get(uid)
    if not up or up["code"] != code:
        raise HTTPException(404, "Unknown upload")
    up["cancelled"] = True
    uploads.pop(uid, None)
    try:
        up["tmp"].unlink(missing_ok=True)
    except PermissionError:
        # An in-flight chunk closes the file and removes it after noticing cancellation.
        pass
    return {"ok": True}


@app.post("/api/room/{code}/uploads")
async def start_upload(code: str, request: Request):
    body = await request.json()
    name = movies.sanitize(body.get("name", ""))
    suffix = Path(name).suffix.lower()
    if suffix not in movies.ALLOWED_EXT:
        raise HTTPException(400, "Only .mp4, .m4v, .webm or .mkv files are supported")
    size = int(body.get("size") or 0)
    if size <= 0 or size > 50 * 1024 ** 3:
        raise HTTPException(400, "Invalid file size")
    uid = uuid.uuid4().hex[:12]
    tmp = movies.room_dir(code) / f".{uid}.part"
    uploads[uid] = {
        "code": code, "tmp": tmp, "name": name, "size": size,
        "next": 0, "received": 0, "started": time.time(), "cancelled": False,
    }
    return {"upload_id": uid, "chunk": movies.CHUNK}


@app.put("/api/room/{code}/uploads/{uid}/{index}")
async def put_chunk(code: str, uid: str, index: int, request: Request):
    up = uploads.get(uid)
    if not up or up["code"] != code:
        raise HTTPException(404, "Unknown upload")
    if up["cancelled"]:
        raise HTTPException(410, "Upload canceled")
    if index != up["next"]:
        raise HTTPException(409, "Chunk out of order")
    got = 0
    try:
        with open(up["tmp"], "ab") as f:
            async for b in request.stream():
                if up["cancelled"]:
                    break
                f.write(b)
                got += len(b)
    finally:
        if up["cancelled"]:
            up["tmp"].unlink(missing_ok=True)
    if up["cancelled"]:
        raise HTTPException(410, "Upload canceled")
    up["next"] += 1
    up["received"] += got
    return {"received": up["received"]}


@app.post("/api/room/{code}/uploads/{uid}/complete")
async def complete_upload(code: str, uid: str):
    up = uploads.pop(uid, None)
    if not up or up["code"] != code:
        raise HTTPException(404, "Unknown upload")
    if up["received"] != up["size"]:
        up["tmp"].unlink(missing_ok=True)
        raise HTTPException(400, f"Incomplete upload: got {up['received']} of {up['size']} bytes")
    dest = movies.room_dir(code) / up["name"]
    up["tmp"].rename(dest)
    fixed = False
    if movies.needs_faststart(dest):
        fixed = await asyncio.to_thread(movies.fix_faststart, dest)
    movie = {"name": dest.name, "size": dest.stat().st_size}
    room = manager.get(code)
    if room:
        await manager.broadcast(room, {"type": "movie_added", "movie": movie})
    return {"name": dest.name, "size": dest.stat().st_size, "faststart_fixed": fixed}


@app.websocket("/ws/{code}")
async def ws_endpoint(ws: WebSocket, code: str):
    await ws.accept()
    try:
        first = await ws.receive_json()
    except Exception:
        await ws.close()
        return
    if first.get("type") != "join":
        await ws.send_json({"type": "error", "message": "Bad handshake"})
        await ws.close()
        return
    code = code.upper()
    room = manager.get(code)
    if not room:
        await ws.send_json({"type": "error", "message": "Room not found"})
        await ws.close()
        return
    if len(room["members"]) >= 2:
        await ws.send_json({"type": "error", "message": "This room already has two people"})
        await ws.close()
        return
    member = manager.make_member(first.get("name"))
    member["creator"] = len(room["members"]) == 0
    room["members"][member["id"]] = member
    manager.conns[member["id"]] = ws
    partner = next((m for k, m in room["members"].items() if k != member["id"]), None)
    await ws.send_json({
        "type": "joined", "code": code, "id": member["id"],
        "name": member["name"], "creator": member["creator"], "partner": partner,
    })
    if partner:
        await manager.broadcast(room, {"type": "partner_join", "partner": member}, exclude=member["id"])
    try:
        while True:
            raw = await ws.receive_json()
            t = raw.get("type")
            if t == "ping":
                await ws.send_json({"type": "pong", "ts": int(time.time() * 1000)})
            elif t in ("chat", "movie", "game"):
                out = {"type": t, "from": member["id"], "name": member["name"]}
                if t == "chat":
                    out["text"] = (raw.get("text") or "")[:2000]
                    out["ts"] = int(time.time() * 1000)
                elif t == "movie":
                    out["evt"] = raw.get("evt")
                    out["ts"] = int(time.time() * 1000)
                else:
                    out["game"] = raw.get("game")
                    out["evt"] = raw.get("evt")
                await manager.broadcast(room, out, exclude=member["id"])
    except (WebSocketDisconnect, Exception):
        pass
    finally:
        manager.conns.pop(member["id"], None)
        room["members"].pop(member["id"], None)
        await manager.broadcast(room, {"type": "partner_leave", "name": member["name"]})


dist = Path(__file__).resolve().parent / "frontend" / "dist"
if not dist.exists():
    dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=str(dist), html=True), name="spa")
