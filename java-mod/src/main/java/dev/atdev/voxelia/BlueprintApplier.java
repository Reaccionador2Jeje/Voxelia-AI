package dev.atdev.voxelia;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.block.Block;
import net.minecraft.registry.Registries;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;

public final class BlueprintApplier {
    private static final int MAX_BLOCKS = 4096;
    private static final int MAX_OFFSET = 32;

    private BlueprintApplier() {}

    public static int apply(ServerWorld world, BlockPos origin, String response) {
        JsonObject root = JsonParser.parseString(response).getAsJsonObject();
        JsonArray placements = root.getAsJsonArray("placements");
        if (placements == null || placements.isEmpty() || placements.size() > MAX_BLOCKS)
            throw new IllegalArgumentException("El plano debe contener entre 1 y 4096 bloques.");

        int placed = 0;
        for (JsonElement element : placements) {
            JsonObject entry = element.getAsJsonObject();
            int x = entry.get("x").getAsInt();
            int y = entry.get("y").getAsInt();
            int z = entry.get("z").getAsInt();
            if (Math.abs(x) > MAX_OFFSET || Math.abs(y) > MAX_OFFSET || Math.abs(z) > MAX_OFFSET)
                throw new IllegalArgumentException("El plano supera el límite de coordenadas ±32.");
            Identifier id = Identifier.tryParse(entry.get("block").getAsString());
            if (id == null) throw new IllegalArgumentException("Identificador de bloque inválido.");
            Block block = Registries.BLOCK.getOrEmpty(id).orElse(null);
            if (block == null || block == net.minecraft.block.Blocks.AIR)
                throw new IllegalArgumentException("Bloque no disponible: " + id);
        }

        for (JsonElement element : placements) {
            JsonObject entry = element.getAsJsonObject();
            BlockPos target = origin.add(entry.get("x").getAsInt(), entry.get("y").getAsInt(), entry.get("z").getAsInt());
            Identifier id = Identifier.of(entry.get("block").getAsString());
            Block block = Registries.BLOCK.get(id);
            if (world.getBlockState(target).isAir()) {
                world.setBlockState(target, block.getDefaultState());
                placed++;
            }
        }
        return placed;
    }
}
