import unittest
from unittest.mock import patch

from voxelia_ai.models import ModelConfig
from voxelia_ai.planner import make_plan
from voxelia_ai.recovery import generate_with_recovery


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.config = ModelConfig("ollama", "Ollama", "qwen3:8b", "http://localhost:11434/v1")

    def test_invalid_remote_response_gets_repair_attempt(self):
        valid = make_plan("una torre de piedra")
        with patch("voxelia_ai.recovery.load_model_config", return_value=self.config), patch(
            "voxelia_ai.recovery.generate_blueprint", side_effect=[ValueError("bad JSON"), valid]
        ) as generate:
            blueprint, mode, warning = generate_with_recovery("una torre de piedra")
        self.assertEqual(blueprint, valid)
        self.assertEqual(mode, "remote_ai_repaired")
        self.assertIsNotNone(warning)
        self.assertEqual(generate.call_count, 2)
        self.assertIn("CORRECTED JSON", generate.call_args.kwargs["repair_feedback"].upper())

    def test_remote_outage_falls_back_without_losing_build(self):
        with patch("voxelia_ai.recovery.load_model_config", return_value=self.config), patch(
            "voxelia_ai.recovery.generate_blueprint", side_effect=RuntimeError("offline")
        ):
            blueprint, mode, warning = generate_with_recovery("un castillo oscuro")
        self.assertEqual(blueprint, make_plan("un castillo oscuro"))
        self.assertEqual(mode, "local_fallback")
        self.assertIn("plano local", warning)

    def test_bad_configuration_also_falls_back(self):
        with patch("voxelia_ai.recovery.load_model_config", side_effect=ValueError("bad model id")):
            blueprint, mode, warning = generate_with_recovery("una casa")
        self.assertEqual(blueprint, make_plan("una casa"))
        self.assertEqual(mode, "local_fallback")
        self.assertTrue(warning)


if __name__ == "__main__":
    unittest.main()
