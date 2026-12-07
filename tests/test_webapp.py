import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from voxelia_ai.webapp import VoxeliaHandler


class WebAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), VoxeliaHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_homepage_is_served(self):
        with urlopen(self.base + "/") as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"VOXELIA AI", response.read())

    def test_generation_returns_both_edition_bundle(self):
        request = Request(
            self.base + "/api/generate",
            data=json.dumps({"prompt": "una torre de piedra", "mode": "local"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            result = json.loads(response.read())
        self.assertGreater(result["blocks"], 0)
        self.assertEqual(result["filename"], "voxelia-builds.zip")
        self.assertTrue(result["bundle"])

    def test_invalid_prompt_is_rejected(self):
        request = Request(
            self.base + "/api/generate",
            data=json.dumps({"prompt": "", "mode": "local"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
