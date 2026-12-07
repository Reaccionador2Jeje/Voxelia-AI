# CurseForge submission kit

The repository builds two separate Minecraft projects. CurseForge requires a separate project entry for each edition/type; the Java JAR and Bedrock MCPACK are not interchangeable.

## Project A — Java Edition

**Game:** Minecraft  
**Project name:** Voxelia AI Builder (Fabric)  
**Class:** Mods  
**Main category:** Utility  
**Summary:** Generate and place Minecraft structures from natural-language prompts using the Voxelia AI service.  
**Minecraft version:** 1.21.1  
**Mod loader:** Fabric  
**Environment:** Server-side (works on an integrated single-player server when installed in the active game instance)  
**Java:** 21  
**Release type:** Beta for the first public test.

### Description (English, ready to paste)

Voxelia AI Builder brings prompt-based structure generation to Minecraft Java Edition 1.21.1 with Fabric.

Run `/voxelia build <description>` as a player to ask the Voxelia service for a validated building plan. The mod places approved blocks into air only and does not intentionally replace existing blocks.

**Requirements**
- Minecraft Java Edition 1.21.1
- Fabric Loader 0.16.0 or newer
- Fabric API
- Java 21
- The Voxelia Python service running on the Minecraft server host

Start Voxelia from the repository root with `PYTHONPATH=. python3 -m voxelia_ai.webapp`. The default service address is `http://127.0.0.1:8765`. Set `VOXELIA_API_URL` in the Minecraft server process environment only if the service runs at another trusted address.

The service uses the configured model provider and automatically falls back to the local planner if the remote provider is unavailable. Review your world and keep backups before testing.

This is an early beta. It is not affiliated with or endorsed by Mojang or Microsoft.

### File metadata

- File: `voxelia-fabric-0.1.0.jar`
- Display name: `Voxelia Fabric 0.1.0 — Minecraft 1.21.1`
- Supported game version: `1.21.1`
- Loader: Fabric
- Release type: Beta
- Changelog: `First public beta. Adds /voxelia build, validated blueprint requests, and non-overwriting block placement through the Voxelia service.`

## Project B — Bedrock Edition

**Game:** Minecraft  
**Project name:** Voxelia AI Builder (Bedrock)  
**Class:** Addons  
**Main category:** Utility  
**Summary:** Build starter structures in Minecraft Bedrock with simple Voxelia chat commands.  
**Minecraft version:** 1.21.80 or newer (verify the exact version choices available in the portal)  
**Release type:** Beta for the first public test.

### Description (English, ready to paste)

Voxelia AI Builder is an experimental behavior-pack add-on for Minecraft Bedrock Edition.

Activate the behavior pack in your world, then use these chat commands:
- `!voxelia casa` — creates a small wooden house.
- `!voxelia torre` — creates a stone-brick tower.

This first Bedrock preview uses built-in structure templates and does not yet connect to remote AI providers or the Voxelia Python service. The Java Fabric mod has a separate service-connected workflow.

**Requirements**
- Minecraft Bedrock Edition 1.21.80 or newer
- Enable the behavior pack in the world's settings
- Script API dependency declared in the pack manifest

This is an early beta. Back up important worlds before testing. This add-on is not affiliated with or endorsed by Mojang or Microsoft.

### File metadata

- File: `voxelia-bedrock-addon.mcpack`
- Display name: `Voxelia Bedrock 0.1.0 — Minecraft 1.21.80+`
- Supported game version: choose the closest supported 1.21.80+ version shown in CurseForge; do not claim versions not tested
- Release type: Beta
- Changelog: `First Bedrock preview. Adds !voxelia casa and !voxelia torre using built-in behavior-pack script templates.`

## License and ownership

The repository currently has no root `LICENSE` file. GitHub publication alone does not grant permission to reuse the code. In the CurseForge license selector, choose **All Rights Reserved** unless the project owner deliberately adds and adopts an open-source license first. The Java mod metadata is marked All Rights Reserved to match this state.

## Upload and moderation checklist

1. Open the CurseForge Author Portal and sign in.
2. Create the Java project under Minecraft / Mods and enter the Java metadata above.
3. Create a separate Bedrock project under Minecraft / Addons and enter the Bedrock metadata above.
4. Upload the matching build artifact to each project; never upload the Java JAR to the Bedrock project or the MCPACK to Java.
5. Select Beta for these first builds, paste the matching changelog, and submit both files for moderation.
6. Wait for CurseForge approval. A file marked Under Review is not yet publicly available.
7. Add screenshots from actual in-game tests before promoting either project from beta.

CurseForge project titles and descriptions must be in English. The project avatar must be original artwork and at least 400×400 pixels. Do not claim an edition/version is supported until its matching artifact has been tested.
