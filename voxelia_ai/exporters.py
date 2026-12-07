"""Export a validated plan as data packs for Java and Bedrock."""
from __future__ import annotations

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .blueprint import Blueprint

PACK_FORMAT_JAVA = 48  # Minecraft Java 1.21.1


def _function(blueprint: Blueprint) -> str:
    blueprint.validate()
    lines = [
        "# Voxelia AI generated build. Review the preview before running.",
        "# Safe mode: 'keep' places blocks only in air; existing blocks are not replaced.",
        "# Run at the desired origin: execute as @s at @s run function voxelia:build",
    ]
    for p in sorted(blueprint.placements):
        lines.append(f"setblock ~{p.x} ~{p.y} ~{p.z} {p.block} keep")
    return "\n".join(lines) + "\n"


def export_packs(blueprint: Blueprint, output: Path) -> list[Path]:
    blueprint.validate()
    output.mkdir(parents=True, exist_ok=True)
    blueprint_json = json.dumps(blueprint.to_dict(), ensure_ascii=False, indent=2) + "\n"
    function = _function(blueprint)
    files = {
        "java/data/voxelia/function/build.mcfunction": function,
        "java/pack.mcmeta": json.dumps({"pack": {"pack_format": PACK_FORMAT_JAVA, "description": "Voxelia AI generated structure"}}, indent=2) + "\n",
        "bedrock/VoxeliaAI_BP/functions/build.mcfunction": function,
        "bedrock/VoxeliaAI_BP/manifest.json": json.dumps({
            "format_version": 2,
            "header": {"name": "Voxelia AI", "description": "Generated structure function", "uuid": "640a66d0-c0b8-4a0e-8f3c-62dab37e0b11", "version": [0, 1, 0], "min_engine_version": [1, 21, 80]},
            "modules": [{"type": "data", "uuid": "4da635ca-f815-47aa-9eed-31c19217ad1d", "version": [0, 1, 0]}],
        }, indent=2) + "\n",
        "blueprint.json": blueprint_json,
        "PREVIEW.txt": f"{blueprint.title}\nPrompt: {blueprint.prompt}\nBlocks: {len(blueprint.placements)}\nOrigin: feet / executor position\nMode: keep (never replaces existing blocks)\n",
    }
    written = []
    for name, content in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)
    for edition, archive_name in (("java", "voxelia-java-datapack.zip"), ("bedrock", "voxelia-bedrock-pack.mcpack")):
        root = output / edition
        archive_path = output / archive_name
        with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(root))
        written.append(archive_path)
    return written
