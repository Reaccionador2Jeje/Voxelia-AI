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
- **Bedrock 1.21.80+:** import `voxelia-bedrock-pack.mcpack`, activate it in the world, enable cheats, then run `/execute as @s at @s run function build`.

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


## Interfaz web local (preview 0.2)

Voxelia incluye una interfaz web ligera, sin dependencias externas. Iníciala desde la raíz del repositorio:

```sh
PYTHONPATH=. python3 -m voxelia_ai.webapp
```

Abre `http://127.0.0.1:8765` en el navegador. Puedes generar con el planificador local sin claves, o elegir IA si el proveedor ya está configurado en el entorno del servidor. La interfaz muestra una vista superior del plano y descarga un ZIP que contiene el datapack Java, el behavior pack Bedrock, `blueprint.json` y `PREVIEW.txt`. Las credenciales nunca se envían al navegador.

Para escuchar en otra interfaz o puerto, configura `VOXELIA_HOST` y `VOXELIA_PORT` en el entorno antes de iniciar el servidor. No expongas el servidor local a Internet sin añadir autenticación y protección de despliegue.

La vista previa es 2D; todavía no es una integración dentro del cliente de Minecraft. La ejecución en el juego sigue siendo manual mediante los paquetes exportados.


## Recuperación automática de proveedores

La generación remota está protegida por una capa común para OpenAI, OpenRouter y endpoints compatibles como Ollama:

- Reintenta automáticamente fallos temporales de red, timeout, HTTP 429 y errores HTTP 5xx, con pausas progresivas.
- Distingue errores de autenticación/permisos y solicitudes incompatibles sin imprimir claves ni cabeceras.
- Acepta JSON rodeado por bloques Markdown o texto adicional, pero valida estrictamente el plano, los bloques permitidos y los límites antes de exportar.
- Si el modelo devuelve un JSON inválido, realiza un segundo intento con instrucciones de reparación.
- Si el proveedor, la configuración o el modelo siguen fallando, cambia al planificador local y exporta igualmente Java y Bedrock. La interfaz informa que se usó el modo de respaldo.

Esta recuperación no puede corregir una caída externa ni solucionar credenciales inválidas, pero evita que esos fallos destruyan el flujo de creación. El modo de respaldo es determinista y puede producir un diseño más sencillo que el solicitado; el usuario debe revisar la vista previa.


## Integraciones dentro de Minecraft

Voxelia ahora incluye dos paquetes distintos, porque Java y Bedrock no cargan el mismo tipo de modificación:

- **Java Edition 1.21.1 — Fabric:** el mod registra `/voxelia build <descripción>`, consulta el endpoint local `/api/blueprint` y coloca el plano validado en el mundo, sin reemplazar bloques existentes. Requiere Fabric Loader, Fabric API, Java 21 y el servicio Python de Voxelia ejecutándose en la misma máquina que el servidor.
- **Bedrock Edition 1.21.80+ — Add-On:** el paquete de demostración registra `!voxelia casa` y `!voxelia torre` en el chat. Esta primera integración usa plantillas locales; todavía no consume los proveedores IA ni el endpoint Python desde el cliente Bedrock.

Los builds automáticos publican artefactos separados: `.jar` para Fabric y `.mcpack` para Bedrock. No son intercambiables.

### Publicación comunitaria

El objetivo de distribución multiplataforma es **CurseForge**. CurseForge tiene flujos de publicación para mods Java y también guías oficiales para instalar complementos Bedrock. Para mantener compatibilidad correcta, deben crearse dos entradas de proyecto relacionadas: una de Minecraft Java/Fabric y otra de Minecraft Bedrock/Add-On. Los archivos quedan construidos por GitHub Actions; la primera entrega debe subirse desde el panel de autor y pasar la revisión de CurseForge. No se suben automáticamente porque eso requiere una cuenta de autor y credenciales de publicación que no están configuradas en este repositorio.

- Panel de autores: https://authors.curseforge.com/
- Guía oficial de Add-Ons Bedrock: https://blog.curseforge.com/how-to-add-minecraft-bedrock-mods/

Consulta `java-mod/README.md` y `bedrock-addon/README.md` para instalar cada integración.
