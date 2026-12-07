from __future__ import annotations

import argparse
from pathlib import Path

from .exporters import export_packs
from .planner import make_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a safe starter build for Java and Bedrock.")
    parser.add_argument("prompt", help="Describe a tower, house, castle, bridge, or garden")
    parser.add_argument("-o", "--output", type=Path, default=Path("voxelia-output"), help="output directory")
    args = parser.parse_args()
    blueprint = make_plan(args.prompt)
    paths = export_packs(blueprint, args.output)
    print(f"Preview: {args.output / 'PREVIEW.txt'}")
    print(f"Plan: {args.output / 'blueprint.json'} ({len(blueprint.placements)} blocks)")
    print(f"Java pack: {args.output / 'voxelia-java-datapack.zip'}")
    print(f"Bedrock pack: {args.output / 'voxelia-bedrock-pack.mcpack'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
