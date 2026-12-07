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

## Roadmap

1. This safe local planner and cross-edition export format.
2. Preview/edit/approve interaction before building in-game.
3. Optional AI provider that returns only the blueprint schema; provider keys stay server-side and are never included in packs.
4. Native Java and Bedrock in-game integrations, permission checks, rate limits, rollback, and public-server moderation tools.

Voxelia AI is an independent community project and is not affiliated with Mojang or Microsoft. Minecraft is a trademark of Microsoft Corporation. No game files are distributed here.
