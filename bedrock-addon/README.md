# Voxelia AI Builder — Bedrock Add-On

Compatible desde Minecraft Bedrock 1.21.80. Este complemento de chat es una demostración con dos plantillas locales (!voxelia casa y !voxelia torre); no se conecta directamente a proveedores de IA desde el cliente Bedrock.

## Crear una construcción nueva con Voxelia AI

La interfaz web del repositorio genera un plano con el proveedor IA configurado en el servidor (o con el generador local de respaldo) y exporta un paquete Bedrock independiente:

1. Abre la interfaz web de Voxelia AI desde un navegador.
2. Escribe una descripción de hasta 500 caracteres.
3. Selecciona el modo de generación local o IA y genera el plano.
4. Revisa la vista previa y descarga el ZIP.
5. Extrae voxelia-bedrock-pack.mcpack del ZIP.
6. Abre el .mcpack en Android y deja que Minecraft lo importe.
7. En la configuración del mundo, activa el behavior pack Voxelia AI.
8. Habilita los trucos/comandos para ese mundo.
9. Entra al mundo, párate donde quieras ubicar el centro de la construcción y ejecuta:

    /function build

El paquete generado contiene functions/build.mcfunction, su propio UUID para que distintas construcciones puedan coexistir y un archivo VOXELIA-README.txt con instrucciones. El comando coloca bloques usando keep, por lo que no reemplaza bloques que ya existan. La construcción se centra respecto de la posición del jugador y utiliza las coordenadas relativas del plano.

## Importante

- La generación IA ocurre en el servidor web de Voxelia, no dentro del teléfono ni dentro del complemento.
- El servidor debe tener un proveedor IA configurado para usar el modo IA. Si el proveedor falla, Voxelia puede recurrir al generador local y avisar en la interfaz.
- No compartas claves API en el navegador, chat de Minecraft ni archivos del complemento.
- Revisa siempre PREVIEW.txt y blueprint.json antes de ejecutar una construcción.
- El .mcpack exportado es un paquete de comportamiento de construcción generado para esa solicitud; no es el complemento de chat de demostración.
