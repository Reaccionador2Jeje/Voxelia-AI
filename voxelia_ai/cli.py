from __future__ import annotations

import argparse
from pathlib import Path

from .ai_provider import generate_blueprint
from .exporters import export_packs
from .models import load_model_config
from .planner import make_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a safe starter build for Java and Bedrock.")
    parser.add_argument("prompt", help="Describe a tower, house, castle, bridge, or garden")
    parser.add_argument("-o", "--output", type=Path, default=Path("voxelia-output"), help="output directory")
    parser.add_argument("--ai", action="store_true", help="generate the blueprint with the configured AI provider")
    parser.add_argument("--provider", choices=("openai", "openrouter", "ollama"), help="override VOXELIA_PROVIDER for this run")
    args = parser.parse_args()
    if args.ai:
        config = load_model_config(args.provider)
        blueprint = generate_blueprint(args.prompt, config)
        print(f"AI model: {config.display_name} / {config.model}")
    else:
        blueprint = make_plan(args.prompt)
        print("Planner: deterministic local mode")
    export_packs(blueprint, args.output)
    print(f"Preview: {args.output / 'PREVIEW.txt'}")
    print(f"Plan: {args.output / 'blueprint.json'} ({len(blueprint.placements)} blocks)")
    print(f"Java pack: {args.output / 'voxelia-java-datapack.zip'}")
    print(f"Bedrock pack: {args.output / 'voxelia-bedrock-pack.mcpack'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
