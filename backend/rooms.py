import random
import string
import time
import uuid

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class RoomManager:
    def __init__(self):
        self.rooms = {}
        self.conns = {}

    def create(self):
        while True:
            code = "".join(random.choices(ALPHABET, k=6))
            if code not in self.rooms:
                break
        self.rooms[code] = {"members": {}, "created": time.time()}
        return code

    def get(self, code):
        return self.rooms.get(code)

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
