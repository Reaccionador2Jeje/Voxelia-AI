package dev.atdev.voxelia;

import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.block.Block;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.concurrent.CompletableFuture;

import static net.minecraft.server.command.CommandManager.argument;
import static net.minecraft.server.command.CommandManager.literal;

public final class VoxeliaMod implements ModInitializer {
    private static final HttpClient HTTP = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(5)).build();
    private static final String API = System.getenv().getOrDefault(
            "VOXELIA_API_URL", "http://127.0.0.1:8765");

    @Override
    public void onInitialize() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
                dispatcher.register(literal("voxelia")
                        .then(literal("build")
                                .then(argument("description", StringArgumentType.greedyString())
                                        .executes(context -> {
                                            ServerPlayerEntity player = context.getSource().getPlayer();
                                            String prompt = StringArgumentType.getString(context, "description");
                                            if (prompt.isBlank() || prompt.length() > 500) {
                                                context.getSource().sendError(Text.literal("Describe una construcción de 1 a 500 caracteres."));
                                                return 0;
                                            }
                                            player.sendMessage(Text.literal("Voxelia: preparando tu construcción..."), false);
                                            MinecraftServer server = context.getSource().getServer();
                                            BlockPos origin = player.getBlockPos().add(0, 0, 2);
                                            ServerWorld world = player.getServerWorld();
                                            requestBlueprint(prompt).whenComplete((json, error) -> server.execute(() -> {
                                                if (error != null) {
                                                    player.sendMessage(Text.literal("Voxelia no pudo conectar con el servicio local: " + safeMessage(error)), false);
                                                    return;
                                                }
                                                try {
                                                    int placed = BlueprintApplier.apply(world, origin, json);
                                                    player.sendMessage(Text.literal("Voxelia terminó: " + placed + " bloques colocados."), false);
                                                } catch (Exception ex) {
                                                    player.sendMessage(Text.literal("Plano rechazado: " + safeMessage(ex)), false);
                                                }
                                            }));
                                            return 1;
                                        }))));
        Voxelia.LOG.info("Voxelia Fabric mod loaded. API: {}", API);
    }

    private static CompletableFuture<String> requestBlueprint(String prompt) {
        String payload = "{\"prompt\":" + com.google.gson.GsonBuilder.class.getName();
        payload = new com.google.gson.Gson().toJson(java.util.Map.of("prompt", prompt));
        HttpRequest request = HttpRequest.newBuilder(URI.create(API + "/api/blueprint"))
                .timeout(Duration.ofSeconds(60))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(payload)).build();
        return HTTP.sendAsync(request, HttpResponse.BodyHandlers.ofString())
                .thenApply(response -> {
                    if (response.statusCode() < 200 || response.statusCode() >= 300)
                        throw new IllegalStateException("HTTP " + response.statusCode() + ": " + response.body());
                    return response.body();
                });
    }

    private static String safeMessage(Throwable error) {
        Throwable cause = error.getCause() == null ? error : error.getCause();
        String message = cause.getMessage();
        return message == null ? cause.getClass().getSimpleName() : message;
    }
}
