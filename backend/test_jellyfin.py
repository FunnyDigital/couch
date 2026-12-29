import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

from backend import jellyfin


class JellyfinRequestHandler(BaseHTTPRequestHandler):
    requests = []

    def do_GET(self):
        type(self).requests.append((self.path, self.headers.get("X-Emby-Token"), self.headers.get("Range")))
        if self.path.startswith("/Items?"):
            body = json.dumps({
                "Items": [{"Id": "item-1", "Name": "Sample", "Type": "Movie", "ProductionYear": 2024}],
                "TotalRecordCount": 1,
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/Videos/item-1/stream"):
            body = b"abc"
            self.send_response(206)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Range", "bytes 2-4/10")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        pass


class JellyfinIntegrationTests(unittest.TestCase):
    def test_catalog_and_range_stream_use_backend_credentials(self):
        JellyfinRequestHandler.requests.clear()
        server = HTTPServer(("127.0.0.1", 0), JellyfinRequestHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with patch.dict(os.environ, {
                "JELLYFIN_URL": f"http://127.0.0.1:{server.server_port}",
                "JELLYFIN_API_KEY": "test-key",
            }):
                result = jellyfin.list_items()
                upstream = jellyfin.open_stream("item-1", "bytes=2-4")
                try:
                    streamed = upstream.read()
                    status = upstream.status
                finally:
                    upstream.close()

            self.assertEqual(result["items"][0]["name"], "Sample")
            self.assertEqual(result["total"], 1)
            self.assertEqual((status, streamed), (206, b"abc"))
            self.assertEqual(JellyfinRequestHandler.requests[0][1], "test-key")
            self.assertEqual(JellyfinRequestHandler.requests[1][1:], ("test-key", "bytes=2-4"))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
