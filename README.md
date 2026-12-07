# Voxelia AI

**Imagina tu mundo; Voxelia lo construye.** A cross-edition Minecraft building project for Java and Bedrock.

## Prototype 0.1

This first local prototype turns a short Spanish prompt into a bounded block blueprint and exports a Java datapack and a Bedrock behavior pack. The starter planner recognizes tower, house, castle, bridge, and garden requests, with a small material palette.

> This version is a deterministic prototype, **not yet connected to an AI model**. The module boundary is deliberately small so a future AI provider can propose a blueprint; the validator remains the authority before any plan is exported.

### Generate packs

Requires Python 3.10+ and no third-party packages.

```sh
python3 -m voxelia_ai.cli "un castillo oscuro de piedra" -o build/demo
```

This writes a human-readable preview, a versioned `blueprint.json`, a Java datapack ZIP, and a Bedrock `.mcpack`. The same edition-neutral function is used by both exports. Functions use `setblock ... keep`: they only place blocks in air and never overwrite existing blocks. Review the preview and run the function only in a suitable location.

Run tests from this directory:

```sh
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

### Run the generated function

- **Java 1.21.1:** install `voxelia-java-datapack.zip` in the world's `datapacks` folder and reload. Execute at the desired origin with `execute as @s at @s run function voxelia:build`.
- **Bedrock 1.21.80+:** import `voxelia-bedrock-pack.mcpack`, activate it in the world, enable cheats, then run `/execute as @s at @s run function voxelia:build`.

The server operator should review the generated preview and control who can invoke the function. The plan is relative to the executor's position; no external network, AI key, router, or host permissions are involved.

## Modelos y proveedores preconfigurados

El catálogo está en `config/models.json` y deja cada proveedor con `display_name`, `model` y `base_url`. Incluye presets para OpenAI, OpenRouter y Ollama local. El preset de OpenRouter exige que pongas el ID exacto disponible en tu cuenta; el catálogo no asume que todos los modelos están habilitados.

Los valores se pueden cambiar por variables de entorno sin modificar el código:

```sh
export VOXELIA_PROVIDER=ollama  # openai | openrouter | ollama
export VOXELIA_MODEL=qwen3:8b
export VOXELIA_BASE_URL=http://localhost:11434/v1
# Para servicios con clave, usa una variable de entorno; no la pegues en archivos, prompts ni comandos guardados.
export VOXELIA_API_KEY='tu-clave-local'
```

Para OpenAI el preset usa `gpt-6.2-sol` y `https://api.openai.com/v1`; para Ollama, `qwen3:8b` y `http://localhost:11434/v1`. Confirma que el modelo aparezca habilitado en tu cuenta o descargado localmente. El cargador rechaza URLs HTTP remotas y evita mostrar la clave al serializar la configuración. La clave nunca se incluye en un blueprint ni en los paquetes del juego.

Puedes inspeccionar los presets desde Python:

```python
from voxelia_ai.models import list_model_presets, load_model_config
print(list_model_presets())
print(load_model_config().safe_dict())
```

### Generar con un modelo

El modo de IA está disponible con `--ai`. Es el único modo que envía la descripción al proveedor; puede consumir cuota o generar costos según tu cuenta. El modo local sin ese flag no hace solicitudes de red.

```sh
# Ollama local (asegúrate de tener Ollama activo y qwen3:8b descargado)
VOXELIA_PROVIDER=ollama VOXELIA_MODEL=qwen3:8b \\
  python3 -m voxelia_ai.cli --ai "un castillo de piedra con una entrada grande" -o build/castillo

# OpenAI: define VOXELIA_API_KEY de forma segura en tu entorno antes de ejecutarlo
VOXELIA_PROVIDER=openai VOXELIA_API_KEY="$VOXELIA_API_KEY" \\
  python3 -m voxelia_ai.cli --ai "una casa de madera con ventanas" -o build/casa

# OpenRouter: selecciona un ID exacto de tu catálogo/cuenta
VOXELIA_PROVIDER=openrouter VOXELIA_MODEL='provider/model-id' VOXELIA_API_KEY="$VOXELIA_API_KEY" \\
  python3 -m voxelia_ai.cli --ai "un puente de ladrillo" -o build/puente
```

El adaptador usa OpenAI Responses API para OpenAI y el formato OpenAI-compatible Chat Completions para OpenRouter/Ollama. Las respuestas de la IA pasan por el mismo validador de lista permitida, coordenadas, duplicados y límite de bloques; si la respuesta no cumple el esquema, se rechaza y no se exporta. La clave solo se adjunta a la llamada desde el proceso y nunca se imprime ni se empaqueta. **La IA propone un plano: revisa `PREVIEW.txt` y el `blueprint.json` antes de ejecutarlo en el mundo.**

Las pruebas mockean las respuestas HTTP; no contactan proveedores ni consumen créditos.

## Roadmap

1. Safe local planner, cross-edition export, and model/provider configuration.
2. AI generation through configured APIs, with strict blueprint validation.
3. Preview/edit/approve interaction before building in-game.
4. Native Java and Bedrock in-game integrations, permission checks, rate limits, rollback, and public-server moderation tools.

Official references: [OpenAI models](https://developers.openai.com/api/docs/models), [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility). OpenRouter's model ID and endpoint may vary by provider catalog/account; set them in `config/models.json` or override them with environment variables.

Voxelia AI is an independent community project and is not affiliated with Mojang or Microsoft. Minecraft is a trademark of Microsoft Corporation. No game files are distributed here.

## Roadmap

1. Safe local planner, cross-edition export, and model/provider configuration.
2. Connect an optional AI provider that returns only the blueprint schema; provider keys stay server-side and are never included in packs.
3. Preview/edit/approve interaction before building in-game.
4. Native Java and Bedrock in-game integrations, permission checks, rate limits, rollback, and public-server moderation tools.

Official references: [OpenAI models](https://developers.openai.com/api/docs/models), [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility). OpenRouter's model ID and endpoint may vary by provider catalog/account; set them in `config/models.json` or override them with environment variables.

Voxelia AI is an independent community project and is not affiliated with Mojang or Microsoft. Minecraft is a trademark of Microsoft Corporation. No game files are distributed here.

Voxelia AI is an independent community project and is not affiliated with Mojang or Microsoft. Minecraft is a trademark of Microsoft Corporation. No game files are distributed here.
