import asyncio
import tempfile
import unittest
from pathlib import Path

from backend import main
from backend.rooms import RoomManager


class RoomPersistenceTests(unittest.TestCase):
    def test_room_and_uploaded_video_survive_manager_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RoomManager(directory)
            code = manager.create()
            movie = Path(directory) / "movies" / code.lower() / "movie.mp4"
            movie.write_bytes(b"video")

            restored = RoomManager(directory).get(code.lower())

            self.assertIsNotNone(restored)
            self.assertEqual(restored["created"], manager.get(code)["created"])
            self.assertTrue(movie.is_file())

    def test_cancel_upload_removes_partial_file_and_record(self):
        with tempfile.TemporaryDirectory() as directory:
            uid = "test-upload"
            path = Path(directory) / "video.part"
            path.write_bytes(b"partial")
            main.uploads[uid] = {"code": "ABCDEF", "tmp": path, "cancelled": False}
            try:
                result = asyncio.run(main.cancel_upload("ABCDEF", uid))
            finally:
                main.uploads.pop(uid, None)

            self.assertEqual(result, {"ok": True})
            self.assertFalse(path.exists())
            self.assertNotIn(uid, main.uploads)


if __name__ == "__main__":
    unittest.main()
