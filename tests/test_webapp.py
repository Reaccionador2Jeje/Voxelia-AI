import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch

from voxelia_ai.webapp import VoxeliaHandler
from voxelia_ai.planner import make_plan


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

    def test_blueprint_endpoint_returns_schema_for_mod(self):
        with patch("voxelia_ai.webapp.generate_with_recovery", return_value=(make_plan("una torre"), "local_fallback", "offline")):
            request = Request(
                self.base + "/api/blueprint",
                data=json.dumps({"prompt": "una torre", "mode": "ai"}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request) as response:
                result = json.loads(response.read())
        self.assertIn("placements", result)
        self.assertGreater(len(result["placements"]), 0)
        self.assertEqual(result["generation_mode"], "local_fallback")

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
