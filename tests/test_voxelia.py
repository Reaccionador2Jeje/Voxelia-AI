import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from voxelia_ai.blueprint import Blueprint, BlockPlacement
from voxelia_ai.exporters import export_packs
from voxelia_ai.planner import make_plan
from voxelia_ai.models import list_model_presets, load_model_config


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

    def test_both_exports_and_safe_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            export_packs(make_plan("puente de ladrillo"), output)
            java = output / "java/data/voxelia/function/build.mcfunction"
            bedrock = output / "bedrock/VoxeliaAI_BP/functions/build.mcfunction"
            self.assertEqual(java.read_text(), bedrock.read_text())
            self.assertIn(" keep", java.read_text())
            with ZipFile(output / "voxelia-java-datapack.zip") as z:
                self.assertIn("data/voxelia/function/build.mcfunction", z.namelist())
            with ZipFile(output / "voxelia-bedrock-pack.mcpack") as z:
                self.assertIn("VoxeliaAI_BP/manifest.json", z.namelist())
                manifest = json.loads(z.read("VoxeliaAI_BP/manifest.json"))
                self.assertEqual(manifest["format_version"], 2)


if __name__ == "__main__":
    unittest.main()
