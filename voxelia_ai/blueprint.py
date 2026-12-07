"""Validated, edition-neutral building plans for Voxelia AI."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

SCHEMA_VERSION = 1
MAX_BLOCKS = 4096
MAX_COORDINATE = 32
ALLOWED_BLOCKS = {
    "minecraft:stone", "minecraft:stone_bricks", "minecraft:bricks",
    "minecraft:oak_planks", "minecraft:spruce_planks", "minecraft:birch_planks",
    "minecraft:dark_oak_planks", "minecraft:deepslate_bricks",
    "minecraft:sandstone", "minecraft:cobblestone", "minecraft:mossy_cobblestone",
    "minecraft:glass", "minecraft:oak_log", "minecraft:oak_fence",
    "minecraft:stone_brick_stairs", "minecraft:lantern", "minecraft:torch",
    "minecraft:grass_block", "minecraft:dirt", "minecraft:oak_leaves",
    "minecraft:flowering_azalea_leaves", "minecraft:poppy", "minecraft:dandelion",
}


@dataclass(frozen=True, order=True)
class BlockPlacement:
    x: int
    y: int
    z: int
    block: str

    def validate(self) -> None:
        for axis, value in (("x", self.x), ("y", self.y), ("z", self.z)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{axis} must be an integer")
            if abs(value) > MAX_COORDINATE:
                raise ValueError(f"{axis} exceeds the safe limit of ±{MAX_COORDINATE}")
        if self.block not in ALLOWED_BLOCKS:
            raise ValueError(f"block is not in the safe palette: {self.block}")


@dataclass(frozen=True)
class Blueprint:
    title: str
    prompt: str
    structure: str
    material: str
    placements: tuple[BlockPlacement, ...]

    def validate(self) -> None:
        if not self.title or len(self.title) > 64:
            raise ValueError("title must be between 1 and 64 characters")
        if len(self.prompt) > 500:
            raise ValueError("prompt is too long (maximum 500 characters)")
        if len(self.placements) > MAX_BLOCKS:
            raise ValueError(f"plan exceeds the safe limit of {MAX_BLOCKS} blocks")
        seen: set[tuple[int, int, int]] = set()
        for placement in self.placements:
            placement.validate()
            pos = (placement.x, placement.y, placement.z)
            if pos in seen:
                raise ValueError(f"duplicate placement at {pos}")
            seen.add(pos)
        if not self.placements:
            raise ValueError("blueprint must contain at least one block")

    def to_dict(self) -> dict:
        self.validate()
        return {
            "schema_version": SCHEMA_VERSION,
            "title": self.title,
            "prompt": self.prompt,
            "structure": self.structure,
            "material": self.material,
            "placements": [asdict(p) for p in sorted(self.placements)],
        }


def checked(placements: Iterable[BlockPlacement]) -> tuple[BlockPlacement, ...]:
    """Deduplicate by position, rejecting conflicting blocks."""
    by_pos: dict[tuple[int, int, int], BlockPlacement] = {}
    for p in placements:
        p.validate()
        key = (p.x, p.y, p.z)
        old = by_pos.get(key)
        if old and old.block != p.block:
            raise ValueError(f"conflicting blocks at {key}")
        by_pos[key] = p
    return tuple(by_pos.values())
