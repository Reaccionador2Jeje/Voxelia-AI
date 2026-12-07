"""Provider-independent recovery so remote model failures do not lose a build."""
from __future__ import annotations

from .ai_provider import generate_blueprint
from .models import load_model_config
from .planner import make_plan


def generate_with_recovery(prompt: str, provider: str | None = None):
    """Return (blueprint, mode, warning); always preserve a valid local result."""
    try:
        config = load_model_config(provider)
    except (ValueError, OSError) as exc:
        return make_plan(prompt), "local_fallback", f"No se pudo configurar el proveedor ({exc}). Se creó un plano local."

    try:
        return generate_blueprint(prompt, config), "remote_ai", None
    except ValueError as first_error:
        try:
            plan = generate_blueprint(
                prompt,
                config,
                repair_feedback=(
                    "Your previous response was invalid: " + str(first_error)
                    + ". Return ONLY a corrected JSON object matching the required schema. "
                    "Use only allowed blocks and valid bounded coordinates."
                ),
            )
            return plan, "remote_ai_repaired", "Voxelia detectó y corrigió una respuesta inválida del modelo."
        except (ValueError, RuntimeError, OSError) as second_error:
            return make_plan(prompt), "local_fallback", (
                "El proveedor no entregó un plano válido tras dos intentos. "
                "Voxelia generó un plano local para que puedas continuar. "
                f"Detalle: {second_error}"
            )
    except (RuntimeError, OSError) as exc:
        return make_plan(prompt), "local_fallback", (
            "El proveedor remoto no está disponible. Voxelia generó un plano local para que no pierdas tu construcción. "
            f"Detalle: {exc}"
        )
