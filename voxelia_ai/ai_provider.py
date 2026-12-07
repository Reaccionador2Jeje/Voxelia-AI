"""Optional AI-to-blueprint adapter for OpenAI Responses and compatible chat APIs."""
from __future__ import annotations

import json
import time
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
                value = content.get("text")
                if isinstance(value, str):
                    chunks.append(value)
    if not chunks:
        raise ValueError("AI provider returned no text output")
    return "\n".join(chunks)


def _extract_chat_text(data: dict[str, Any]) -> str:
    try:
        value = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("AI provider returned an unexpected chat response") from exc
    if isinstance(value, list):
        value = "".join(part.get("text", "") for part in value if isinstance(part, dict))
    if not isinstance(value, str) or not value.strip():
        raise ValueError("AI provider returned no text output")
    return value


def _decode_blueprint(raw_text: str, user_prompt: str) -> Blueprint:
    candidate = raw_text.strip()
    if candidate.startswith("```"):
        lines = candidate.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        candidate = "\n".join(lines).strip()
    try:
        payload = json.loads(candidate)
    except json.JSONDecodeError:
        payload = None
        decoder = json.JSONDecoder()
        for index, char in enumerate(candidate):
            if char == "{":
                try:
                    payload, _ = decoder.raw_decode(candidate[index:])
                    break
                except json.JSONDecodeError:
                    continue
        if payload is None:
            raise ValueError("AI response did not contain a valid JSON object") from None
    if not isinstance(payload, dict):
        raise ValueError("AI response must be a JSON object")
    required = {"title", "structure", "material", "placements"}
    if set(payload) != required or not isinstance(payload["placements"], list):
        raise ValueError("AI JSON does not match the required blueprint schema")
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


def generate_blueprint(prompt: str, config: ModelConfig, *, timeout: float = 45.0, repair_feedback: str | None = None) -> Blueprint:
    """Request, retry transient failures, parse flexibly, then validate strictly."""
    if not prompt.strip() or len(prompt) > 500:
        raise ValueError("describe una construcción en 1–500 caracteres")
    if not config.api_key and config.provider != "ollama":
        raise RuntimeError(f"provider '{config.provider}' needs VOXELIA_API_KEY")

    is_openai = config.provider == "openai"
    endpoint = "/responses" if is_openai else "/chat/completions"
    system_prompt = SYSTEM_PROMPT
    if repair_feedback:
        system_prompt += "\n\nRECOVERY INSTRUCTION: " + repair_feedback
    if is_openai:
        body: dict[str, Any] = {
            "model": config.model, "instructions": system_prompt, "input": prompt,
            "text": {"format": {"type": "json_object"}}, "max_output_tokens": 10000,
        }
    else:
        body = {
            "model": config.model,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"}, "max_tokens": 10000,
        }
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    request = urllib.request.Request(config.base_url.rstrip("/") + endpoint, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")

    response_data = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                response_data = json.loads(response.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 429 or 500 <= exc.code <= 599:
                if attempt < 2:
                    time.sleep(0.4 * (2 ** attempt))
                    continue
                raise RuntimeError(f"AI provider temporarily failed (HTTP {exc.code}) after 3 attempts") from None
            if exc.code in (401, 403):
                raise RuntimeError(f"AI provider rejected authentication/permissions (HTTP {exc.code}); check provider access and API key") from None
            if exc.code == 400:
                raise RuntimeError("AI provider rejected the request (HTTP 400); model or API compatibility may be incorrect") from None
            raise RuntimeError(f"AI provider returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            if attempt < 2:
                time.sleep(0.4 * (2 ** attempt))
                continue
            reason = getattr(exc, "reason", None)
            category = "network/timeout failure" if reason is None else "network failure"
            raise RuntimeError(f"AI provider unavailable after 3 attempts ({category})") from None
    if response_data is None:
        raise RuntimeError("AI provider did not return a response")
    text = _extract_responses_text(response_data) if is_openai else _extract_chat_text(response_data)
    return _decode_blueprint(text, prompt)
