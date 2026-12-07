# Voxelia Fabric mod

Fabric server mod for Minecraft Java Edition 1.21.1. Requires Fabric Loader, Fabric API, Java 21, and the Voxelia Python service.

Start the service on the same machine as the Minecraft server:

```sh
PYTHONPATH=. python3 -m voxelia_ai.webapp
```

Install the built `voxelia-fabric-*.jar` and Fabric API in the server's `mods` folder. Start the server and run as an operator:

```text
/voxelia build a stone castle with a large gate
```

The mod requests a validated blueprint from `http://127.0.0.1:8765/api/blueprint`, then places only into air blocks. Set `VOXELIA_API_URL` in the Minecraft server process environment to use a different trusted service URL. The service should be reachable from the server machine; do not expose it publicly without authentication.
