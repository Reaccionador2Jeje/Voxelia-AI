# Voxelia AI

**Imagina tu mundo; Voxelia lo construye.** Generador de planos para Minecraft Java y Bedrock.

## Interfaz web

Requiere Python 3.10+ y no necesita dependencias externas para el servidor web:

    PYTHONPATH=. python3 -m voxelia_ai.webapp

Abre http://127.0.0.1:8765. Describe una construcción, elige el modo local o IA, genera el plano, revisa la vista previa y descarga `voxelia-builds.zip`. El ZIP incluye `blueprint.json`, `PREVIEW.txt`, un datapack Java y un behavior pack Bedrock.

La web publicada usa una Pages Function en `/api/generate` y tiene como modelo predeterminado **Gemma 4 26B (`@cf/google/gemma-4-26b-a4b-it`) mediante Cloudflare Workers AI**. No requiere claves de proveedor. Si la inferencia falla o se agota la cuota gratuita, Voxelia recurre al generador local y conserva la exportación. El servidor Python local sigue disponible para desarrollo y para los proveedores OpenAI, OpenRouter y Ollama.

## Usar la IA

Configura las variables en el entorno donde se ejecuta Voxelia (nunca en el navegador ni en el repositorio):

    export VOXELIA_PROVIDER=openai
    export VOXELIA_API_KEY='tu-clave'
    export VOXELIA_MODEL='modelo-disponible-en-tu-cuenta'

Para OpenRouter, configura `VOXELIA_PROVIDER=openrouter`, un `VOXELIA_MODEL` válido y `VOXELIA_API_KEY`. Para Ollama, configura `VOXELIA_PROVIDER=ollama`, `VOXELIA_MODEL` y `VOXELIA_BASE_URL=http://localhost:11434/v1`.

La clave nunca se envía al navegador ni se incluye en los paquetes. La salida del modelo pasa por validación de bloques permitidos, coordenadas, duplicados y límite de 4096 bloques. Ante fallos del proveedor, Voxelia puede recurrir al generador local y mostrar una advertencia.

## Instalar la construcción en Minecraft Bedrock (Android)

1. En la web de Voxelia, genera tu construcción y descarga el ZIP.
2. Extrae `voxelia-bedrock-pack.mcpack` del ZIP.
3. Abre el archivo `.mcpack` en Android para importarlo en Minecraft.
4. En los ajustes del mundo, activa el behavior pack importado y habilita los trucos/comandos.
5. Entra al mundo, párate donde quieras ubicar el centro de la construcción y ejecuta `/function build`.

El paquete Bedrock se genera para cada solicitud, con UUID propio para que distintos diseños puedan coexistir. La función usa `setblock ... keep`: coloca bloques únicamente en espacios vacíos y no reemplaza los existentes. Revisa `PREVIEW.txt` antes de ejecutarla.

**Importante:** la IA corre en el servidor web, no dentro de Minecraft ni dentro del celular. Para usarla desde fuera de tu red, la interfaz y API deben estar desplegadas en un servidor HTTPS accesible. No expongas el servidor de desarrollo local a Internet sin autenticación y protección apropiadas. En el Redmi A5 no necesitas instalar Python.

## Minecraft Java

El datapack Java se instala en la carpeta `datapacks` del mundo. Para ejecutar el plano desde la posición del jugador usa `execute as @s at @s run function voxelia:build`.

El mod Fabric de Java 1.21.1 es un componente separado; requiere Java 21, Fabric Loader, Fabric API y el servicio Python disponible desde el servidor Minecraft.

## Pruebas

    PYTHONPATH=. python3 -m unittest discover -s tests -v

## Seguridad y límites

- Máximo 4096 bloques por plano y coordenadas relativas limitadas a ±32.
- Paleta de bloques permitida; no se aceptan comandos, NBT ni bloques fuera de la lista.
- Los planos generados deben revisarse antes de ejecutarlos.
- Voxelia no está afiliado a Mojang ni Microsoft.

Consulta `bedrock-addon/README.md` y `java-mod/README.md` para detalles de las integraciones.

## Publicación web y modelo predeterminado

La web publicada usa Cloudflare Pages para la interfaz y una Pages Function en `functions/api/generate.js` para generar y exportar los paquetes. El modelo predeterminado es **Gemma 4 26B** (`@cf/google/gemma-4-26b-a4b-it`) mediante el Worker privado `voxelia-ai-model`, conectado a Pages con el service binding `MODEL`. El Worker no tiene subdominio público y no necesita claves API.

Workers AI incluye 10.000 Neurons diarios sin cargo en el plan Free. Al agotarse esa cuota, la inferencia puede fallar hasta el reinicio diario y Voxelia usa el generador local como respaldo. En el plan Paid, el uso por encima de la cuota gratuita se factura; no cambies de plan ni habilites facturación sin revisar primero los costos. Consulta la [tarifa oficial de Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/).

El servidor Python (`voxelia_ai.webapp`) sigue disponible para desarrollo local y proveedores alternativos; no es necesario para la versión pública en Pages.
