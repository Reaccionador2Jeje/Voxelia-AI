import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from io import BytesIO
from urllib.request import Request

from voxelia_ai.blueprint import Blueprint, BlockPlacement
from voxelia_ai.exporters import export_packs
from voxelia_ai.planner import make_plan
from voxelia_ai.models import ModelConfig, list_model_presets, load_model_config
from voxelia_ai.ai_provider import generate_blueprint


class PlannerTests(unittest.TestCase):
    def test_prompt_generates_bounded_tower(self):
        plan = make_plan("una torre de piedra")
        self.assertEqual(plan.structure, "torre")
        self.assertTrue(0 < len(plan.placements) <= 4096)
        self.assertTrue(all(abs(p.x) <= 32 and abs(p.z) <= 32 for p in plan.placements))

    def test_house_leaves_doorway(self):
        plan = make_plan("una casa de madera")
        positions = {(p.x, p.y, p.z) for p in plan.placements}
        self.assertNotIn((0, 1, 3), positions)
        self.assertNotIn((0, 2, 3), positions)

    def test_unsafe_block_rejected(self):
        plan = Blueprint("bad", "test", "test", "x", (BlockPlacement(0, 0, 0, "minecraft:tnt"),))
        with self.assertRaises(ValueError):
            plan.validate()

    def test_out_of_bounds_rejected(self):
        plan = Blueprint("bad", "test", "test", "x", (BlockPlacement(33, 0, 0, "minecraft:stone"),))
        with self.assertRaises(ValueError):
            plan.validate()

    def test_provider_presets_and_environment_override(self):
        presets = {p["provider"]: p for p in list_model_presets()}
        self.assertEqual(presets["openai"]["base_url"], "https://api.openai.com/v1")
        self.assertEqual(presets["ollama"]["base_url"], "http://localhost:11434/v1")
        configured = load_model_config("openrouter", environ={
            "VOXELIA_MODEL": "meta-llama/llama-3.3-70b-instruct",
            "VOXELIA_API_KEY": "test-secret",
        })
        self.assertEqual(configured.model, "meta-llama/llama-3.3-70b-instruct")
        self.assertEqual(configured.base_url, "https://openrouter.ai/api/v1")
        self.assertNotIn("test-secret", str(configured.safe_dict()))
        self.assertEqual(configured.safe_dict()["api_key"], "configured")

    def test_rejects_non_https_remote_model_url(self):
        with self.assertRaises(ValueError):
            load_model_config("openai", environ={"VOXELIA_BASE_URL": "http://example.com/v1"})

    def test_openrouter_requires_a_real_model_id(self):
        with self.assertRaises(ValueError):
            load_model_config("openrouter", environ={})

    def test_ai_chat_provider_parses_and_validates_response(self):
        response = {"choices": [{"message": {"content": json.dumps({
            "title": "Torre IA", "structure": "torre", "material": "stone",
            "placements": [{"x": 0, "y": 0, "z": 0, "block": "minecraft:stone_bricks"}],
        })}}]}
        config = ModelConfig("ollama", "Ollama local", "qwen3:8b", "http://localhost:11434/v1")
        with patch("voxelia_ai.ai_provider.urllib.request.urlopen", return_value=BytesIO(json.dumps(response).encode())) as open_url:
            plan = generate_blueprint("una torre", config)
        self.assertEqual(plan.title, "Torre IA")
        request = open_url.call_args.args[0]
        self.assertIsInstance(request, Request)
        self.assertTrue(request.full_url.endswith("/chat/completions"))
        self.assertNotIn("Authorization", request.headers)

    def test_ai_openai_uses_responses_endpoint_and_secret_not_in_payload(self):
        response = {"output": [{"content": [{"type": "output_text", "text": json.dumps({
            "title": "Casa IA", "structure": "casa", "material": "oak",
            "placements": [{"x": 0, "y": 0, "z": 0, "block": "minecraft:oak_planks"}],
        })}]}]}
        config = ModelConfig("openai", "OpenAI", "gpt-6.2-sol", "https://api.openai.com/v1", "secret-for-test")
        with patch("voxelia_ai.ai_provider.urllib.request.urlopen", return_value=BytesIO(json.dumps(response).encode())) as open_url:
            plan = generate_blueprint("una casa", config)
        req = open_url.call_args.args[0]
        self.assertTrue(req.full_url.endswith("/responses"))
        self.assertEqual(req.get_header("Authorization"), "Bearer secret-for-test")
        self.assertNotIn("secret-for-test", req.data.decode())
        self.assertEqual(len(plan.placements), 1)

    def test_ai_rejects_unsafe_model_output(self):
        response = {"choices": [{"message": {"content": json.dumps({
            "title": "Unsafe", "structure": "test", "material": "x",
            "placements": [{"x": 0, "y": 0, "z": 0, "block": "minecraft:tnt"}],
        })}}]}
        config = ModelConfig("ollama", "Ollama local", "qwen3:8b", "http://localhost:11434/v1")
        with patch("voxelia_ai.ai_provider.urllib.request.urlopen", return_value=BytesIO(json.dumps(response).encode())):
            with self.assertRaises(ValueError):
                generate_blueprint("una construcción", config)

    def test_ai_requires_api_key_for_cloud_provider(self):
        config = ModelConfig("openrouter", "OpenRouter", "some/model", "https://openrouter.ai/api/v1")
        with self.assertRaisesRegex(ValueError, "VOXELIA_API_KEY"):
            generate_blueprint("una casa", config)

    def test_both_exports_and_safe_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            export_packs(make_plan("puente de ladrillo"), output)
            java = output / "java/data/voxelia/function/build.mcfunction"
            bedrock = output / "bedrock/functions/build.mcfunction"
            self.assertIn(" keep", java.read_text())
            self.assertIn("function voxelia:build", java.read_text())
            self.assertIn("function build", bedrock.read_text())
            with ZipFile(output / "voxelia-java-datapack.zip") as z:
                self.assertIn("pack.mcmeta", z.namelist())
                self.assertIn("data/voxelia/function/build.mcfunction", z.namelist())
            with ZipFile(output / "voxelia-bedrock-pack.mcpack") as z:
                self.assertIn("manifest.json", z.namelist())
                self.assertIn("functions/build.mcfunction", z.namelist())
                self.assertIn("VOXELIA-README.txt", z.namelist())
                self.assertNotIn("VoxeliaAI_BP/manifest.json", z.namelist())
                manifest = json.loads(z.read("manifest.json"))
                self.assertEqual(manifest["format_version"], 2)
                self.assertEqual(manifest["header"]["min_engine_version"], [1, 21, 80])
                self.assertEqual(manifest["header"]["version"], [1, 0, 0])
                readme = z.read("VOXELIA-README.txt").decode()
                self.assertIn("/function build", readme)
                self.assertIn("Enable cheats", readme)

    def test_each_bedrock_export_gets_unique_pack_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second"
            export_packs(make_plan("una casa"), first)
            export_packs(make_plan("una torre"), second)
            with ZipFile(first / "voxelia-bedrock-pack.mcpack") as z1:
                manifest1 = json.loads(z1.read("manifest.json"))
            with ZipFile(second / "voxelia-bedrock-pack.mcpack") as z2:
                manifest2 = json.loads(z2.read("manifest.json"))
            self.assertNotEqual(manifest1["header"]["uuid"], manifest2["header"]["uuid"])
            self.assertNotEqual(manifest1["modules"][0]["uuid"], manifest2["modules"][0]["uuid"])


if __name__ == "__main__":
    unittest.main()
