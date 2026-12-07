"""Small deterministic starter planner; an AI provider can replace this module later."""
from __future__ import annotations

from .blueprint import BlockPlacement, Blueprint, checked

PALETTE = {
    "piedra": "minecraft:stone_bricks",
    "ladrillo": "minecraft:bricks",
    "arena": "minecraft:sandstone",
    "oscuro": "minecraft:deepslate_bricks",
    "madera": "minecraft:oak_planks",
    "pino": "minecraft:spruce_planks",
}


def _put(out: list[BlockPlacement], x: int, y: int, z: int, block: str) -> None:
    out.append(BlockPlacement(x, y, z, block))


def _floor(out, width, depth, block, y=0):
    for x in range(-(width // 2), width // 2 + 1):
        for z in range(-(depth // 2), depth // 2 + 1):
            _put(out, x, y, z, block)


def make_plan(prompt: str) -> Blueprint:
    """Map a prompt to a safe starter structure without executing user text."""
    prompt = " ".join(prompt.strip().split())
    if not prompt or len(prompt) > 500:
        raise ValueError("describe una construcción en 1–500 caracteres")
    words = prompt.casefold()
    material = next((block for cue, block in PALETTE.items() if cue in words), "minecraft:stone_bricks")
    name = next((cue for cue in ("castillo", "torre", "casa", "puente", "jardín", "jardin") if cue in words), "torre")
    out: list[BlockPlacement] = []

    if name == "torre":
        _floor(out, 5, 5, material)
        for y in range(1, 9):
            for x in range(-2, 3):
                for z in range(-2, 3):
                    if abs(x) == 2 or abs(z) == 2:
                        _put(out, x, y, z, material)
        _floor(out, 5, 5, material, 9)
        title = "Torre de vigilancia"
    elif name == "casa":
        _floor(out, 7, 7, "minecraft:oak_planks")
        for y in range(1, 5):
            for x in range(-3, 4):
                for z in range(-3, 4):
                    if abs(x) == 3 or abs(z) == 3:
                        # Leave a two-block doorway on the south wall.
                        if z == 3 and x == 0 and y <= 2:
                            continue
                        # Window openings remain unfilled so terrain is untouched.
                        if y in (2, 3) and ((abs(x) == 3 and z == 0) or (abs(z) == 3 and x in (-2, 2))):
                            continue
                        _put(out, x, y, z, "minecraft:oak_planks")
        for y, radius in ((5, 3), (6, 2), (7, 1)):
            for x in range(-radius, radius + 1):
                for z in range(-radius, radius + 1):
                    _put(out, x, y, z, "minecraft:spruce_planks")
        title = "Casa acogedora"
    elif name in ("jardín", "jardin"):
        _floor(out, 9, 9, "minecraft:grass_block")
        for x, z in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
            _put(out, x, 1, z, "minecraft:oak_log")
            for dx in range(-1, 2):
                for dz in range(-1, 2):
                    if abs(dx) + abs(dz) <= 2:
                        _put(out, x + dx, 2, z + dz, "minecraft:oak_leaves")
        for x, z, flower in ((-1, -1, "minecraft:poppy"), (1, 1, "minecraft:dandelion"), (-1, 1, "minecraft:dandelion"), (1, -1, "minecraft:poppy")):
            _put(out, x, 1, z, flower)
        title = "Jardín del bosque"
        material = "minecraft:grass_block"
    elif name == "puente":
        for x in range(-5, 6):
            for z in range(-1, 2):
                _put(out, x, 0, z, material)
            if x not in (-5, 5):
                for z in (-1, 1):
                    _put(out, x, 1, z, "minecraft:oak_fence")
        for x in (-5, 5):
            for y in range(1, 4):
                for z in (-1, 1):
                    _put(out, x, y, z, "minecraft:oak_log")
        title = "Puente del valle"
    else:  # castillo
        _floor(out, 11, 11, material)
        for y in range(1, 6):
            for x in range(-5, 6):
                for z in range(-5, 6):
                    if abs(x) == 5 or abs(z) == 5:
                        # Leave a gate through the front wall.
                        if z == 5 and x in (-1, 0, 1) and y <= 3:
                            continue
                        _put(out, x, y, z, material)
        for x, z in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
            for y in range(6, 10):
                _put(out, x, y, z, "minecraft:stone_bricks")
        _floor(out, 11, 11, material, 5)
        title = "Castillo de frontera"

    blueprint = Blueprint(title, prompt, name, material, checked(out))
    blueprint.validate()
    return blueprint
