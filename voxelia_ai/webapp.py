"""Local web interface for generating and downloading Voxelia packs."""
from __future__ import annotations

import base64
import json
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .exporters import export_packs
from .recovery import generate_with_recovery
from .planner import make_plan

WEB_ROOT = Path(__file__).resolve().parents[1] / "web"


class VoxeliaHandler(BaseHTTPRequestHandler):
    server_version = "VoxeliaAI/0.2"

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path not in ("/", "/index.html"):
            self._send(404, "text/plain; charset=utf-8", b"Not found")
            return
        page = WEB_ROOT / "index.html"
        self._send(200, "text/html; charset=utf-8", page.read_bytes())

    def do_POST(self) -> None:
        if self.path == "/api/blueprint":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 1 or length > 16_384:
                    raise ValueError("La solicitud debe tener entre 1 y 16384 bytes.")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError("Solicitud no válida.")
                prompt = payload.get("prompt", "")
                mode = payload.get("mode", "ai")
                if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 500:
                    raise ValueError("Describe una construcción de 1 a 500 caracteres.")
                if mode == "ai":
                    blueprint, generation_mode, warning = generate_with_recovery(prompt, payload.get("provider"))
                elif mode == "local":
                    blueprint, generation_mode, warning = make_plan(prompt), "local", None
                else:
                    raise ValueError("Modo de generación no válido.")
                result = blueprint.to_dict()
                result["generation_mode"] = generation_mode
                result["warning"] = warning
                self._send(200, "application/json; charset=utf-8", json.dumps(result, ensure_ascii=False).encode("utf-8"))
            except (ValueError, json.JSONDecodeError) as exc:
                self._send(400, "application/json; charset=utf-8", json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8"))
            except RuntimeError as exc:
                self._send(502, "application/json; charset=utf-8", json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8"))
            return
        if self.path != "/api/generate":
            self._send(404, "application/json", b'{"error":"Not found"}')
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 16_384:
                raise ValueError("La solicitud debe tener entre 1 y 16384 bytes.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Solicitud no válida.")
            prompt = payload.get("prompt", "")
            mode = payload.get("mode", "local")
            if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 500:
                raise ValueError("Describe una construcción de 1 a 500 caracteres.")
            if mode not in ("local", "ai"):
                raise ValueError("Modo de generación no válido.")
            warning = None
            generation_mode = "local"
            if mode == "ai":
                blueprint, generation_mode, warning = generate_with_recovery(prompt, payload.get("provider"))
            else:
                blueprint = make_plan(prompt)

            with tempfile.TemporaryDirectory(prefix="voxelia-") as tmp:
                root = Path(tmp)
                export_packs(blueprint, root)
                bundle = root / "voxelia-builds.zip"
                with ZipFile(bundle, "w", ZIP_DEFLATED) as archive:
                    archive.write(root / "voxelia-java-datapack.zip", "voxelia-java-datapack.zip")
                    archive.write(root / "voxelia-bedrock-pack.mcpack", "voxelia-bedrock-pack.mcpack")
                    archive.write(root / "blueprint.json", "blueprint.json")
                    archive.write(root / "PREVIEW.txt", "PREVIEW.txt")
                result = {
                    "title": blueprint.title,
                    "prompt": blueprint.prompt,
                    "blocks": len(blueprint.placements),
                    "placements": [p.__dict__ for p in blueprint.placements],
                    "preview": (root / "PREVIEW.txt").read_text(encoding="utf-8"),
                    "bundle": base64.b64encode(bundle.read_bytes()).decode("ascii"),
                    "filename": "voxelia-builds.zip",
                    "generation_mode": generation_mode,
                    "warning": warning,
                }
            body = json.dumps(result, ensure_ascii=False).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", body)
        except (ValueError, json.JSONDecodeError) as exc:
            body = json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
            self._send(400, "application/json; charset=utf-8", body)
        except RuntimeError as exc:
            body = json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
            self._send(502, "application/json; charset=utf-8", body)

    def log_message(self, fmt: str, *args) -> None:
        # Keep local logs concise and never log request bodies or headers.
        print("Voxelia:", fmt % args)


def main() -> None:
    import os
    host = os.environ.get("VOXELIA_HOST", "127.0.0.1")
    port = int(os.environ.get("VOXELIA_PORT", "8765"))
    server = ThreadingHTTPServer((host, port), VoxeliaHandler)
    print(f"Voxelia AI listo en http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nCerrando Voxelia AI.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
