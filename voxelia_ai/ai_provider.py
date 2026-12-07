"""Optional AI-to-blueprint adapter for OpenAI Responses and compatible chat APIs."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from .blueprint import BlockPlacement, Blueprint
from .models import ModelConfig

SYSTEM_PROMPT = """You design small Minecraft structures for Voxelia AI.
Return only one JSON object with exactly these keys: title, structure, material, placements.
placements is an array of objects with integer x, y, z and a block identifier.
Coordinates are relative to the player position; keep the entire structure within ±32 blocks per axis and use at most 4096 blocks.
Use only ordinary Minecraft blocks from this allowlist:
minecraft:stone, minecraft:stone_bricks, minecraft:bricks, minecraft:oak_planks, minecraft:spruce_planks, minecraft:birch_planks, minecraft:dark_oak_planks, minecraft:deepslate_bricks, minecraft:sandstone, minecraft:cobblestone, minecraft:mossy_cobblestone, minecraft:glass, minecraft:oak_log, minecraft:oak_fence, minecraft:stone_brick_stairs, minecraft:lantern, minecraft:torch, minecraft:grass_block, minecraft:dirt, minecraft:oak_leaves, minecraft:flowering_azalea_leaves, minecraft:poppy, minecraft:dandelion.
Do not include commands, code, NBT, block states, redstone contraptions, or instructions. Never put blocks into the output except as placements.
"""


def _extract_responses_text(data: dict[str, Any]) -> str:
    chunks: list[str] = []
    for item in data.get("output", []):
        if not isinstance(item, dict):
            continue
        for content in item.get("content", []):
            if isinstance(content, dict) and content.get("type") in {"output_text", "text"}:
                text = content.get("text")
                if isinstance(text, str):
                    chunks.append(text)
    if not chunks:
        raise ValueError("AI provider returned no text output")
    return "\n".join(chunks)


def _extract_chat_text(data: dict[str, Any]) -> str:
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("AI provider returned an unexpected chat response") from exc
    if isinstance(text, list):
        text = "".join(part.get("text", "") for part in text if isinstance(part, dict))
    if not isinstance(text, str) or not text.strip():
        raise ValueError("AI provider returned no text output")
    return text


def _decode_blueprint(raw_text: str, user_prompt: str) -> Blueprint:
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError("AI response was not valid JSON; try again or use local mode") from exc
    if not isinstance(payload, dict):
        raise ValueError("AI response must be a JSON object")
    required = {"title", "structure", "material", "placements"}
    if set(payload) != required:
        raise ValueError("AI JSON must contain exactly: title, structure, material, placements")
    if not isinstance(payload["placements"], list):
        raise ValueError("AI placements must be a list")
    placements = []
    for entry in payload["placements"]:
        if not isinstance(entry, dict) or set(entry) != {"x", "y", "z", "block"}:
            raise ValueError("each placement must contain exactly x, y, z, and block")
        placements.append(BlockPlacement(entry["x"], entry["y"], entry["z"], entry["block"]))
    if not all(isinstance(payload[key], str) for key in ("title", "structure", "material")):
        raise ValueError("AI title, structure, and material must be strings")
    blueprint = Blueprint(payload["title"], user_prompt, payload["structure"], payload["material"], tuple(placements))
    blueprint.validate()
    return blueprint


def generate_blueprint(prompt: str, config: ModelConfig, *, timeout: float = 60.0) -> Blueprint:
    """Ask the selected provider for JSON and validate it before returning.

    API keys are attached only to the in-memory HTTP request. They are never
    included in errors, logs, output packs, or serialized blueprint data.
    """
    if not prompt.strip() or len(prompt) > 500:
        raise ValueError("describe una construcción en 1–500 caracteres")
    if not config.api_key and config.provider != "ollama":
        raise ValueError(f"provider '{config.provider}' needs VOXELIA_API_KEY")

    is_openai = config.provider == "openai"
    endpoint = "/responses" if is_openai else "/chat/completions"
    body: dict[str, Any]
    if is_openai:
        body = {
            "model": config.model,
            "instructions": SYSTEM_PROMPT,
            "input": prompt,
            "text": {"format": {"type": "json_object"}},
            "max_output_tokens": 10000,
        }
    else:
        body = {
            "model": config.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 10000,
        }
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    request = urllib.request.Request(
        config.base_url.rstrip("/") + endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Read provider error without echoing headers or the secret.
        detail = exc.read(1000).decode("utf-8", errors="replace")
        raise RuntimeError(f"AI provider returned HTTP {exc.code}: {detail}") from None
    except urllib.error.URLError as exc:
        reason = str(getattr(exc, "reason", "network error"))
        raise RuntimeError(f"could not reach AI provider: {reason}") from None
    except TimeoutError:
        raise RuntimeError("AI provider request timed out") from None

    text = _extract_responses_text(response_data) if is_openai else _extract_chat_text(response_data)
    return _decode_blueprint(text, prompt)
