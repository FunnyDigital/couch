import json
import logging
import os
import random
import re
import time
import uuid
from pathlib import Path

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
ROOM_CODE = re.compile(r"^[A-Z2-9]{6}$")
logger = logging.getLogger(__name__)


class RoomManager:
    def __init__(self, data_dir=None):
        self.rooms = {}
        self.conns = {}
        self.data_dir = Path(data_dir or os.environ.get("COUCH_DATA", "data"))
        self.room_records = self.data_dir / "rooms"

    def create(self):
        while True:
            code = "".join(random.choices(ALPHABET, k=6))
            movie_dir = self.data_dir / "movies" / code.lower()
            if (
                code not in self.rooms
                and not self._record_path(code).exists()
                and not movie_dir.exists()
            ):
                break
        created = time.time()
        self._save_record(code, created)
        (self.data_dir / "movies" / code.lower()).mkdir(parents=True, exist_ok=True)
        self.rooms[code] = {"members": {}, "created": created}
        return code

    def get(self, code):
        code = (code or "").upper()
        if not ROOM_CODE.fullmatch(code):
            return None
        room = self.rooms.get(code)
        if room:
            return room

        record = self._record_path(code)
        created = None
        if record.is_file():
            try:
                data = json.loads(record.read_text(encoding="utf-8"))
                created = float(data["created"])
            except (OSError, ValueError, KeyError, TypeError) as exc:
                logger.warning("Unable to read saved room record %s: %s", code, exc)
                return None
        elif (self.data_dir / "movies" / code.lower()).is_dir():
            created = time.time()
            self._save_record(code, created)
        if created is None:
            return None

        room = {"members": {}, "created": created}
        self.rooms[code] = room
        return room

    def _record_path(self, code):
        return self.room_records / f"{code}.json"

    def _save_record(self, code, created):
        self.room_records.mkdir(parents=True, exist_ok=True)
        self._record_path(code).write_text(
            json.dumps({"code": code, "created": created}),
            encoding="utf-8",
        )

    def make_member(self, name):
        return {"id": uuid.uuid4().hex[:8], "name": (name or "guest")[:24], "creator": False}

    async def send_to(self, room, pid, msg):
        ws = self.conns.get(pid)
        if ws:
            try:
                await ws.send_json(msg)
            except Exception:
                pass

    async def broadcast(self, room, msg, exclude=None):
        for pid in list(room["members"].keys()):
            if pid != exclude:
                await self.send_to(room, pid, msg)
