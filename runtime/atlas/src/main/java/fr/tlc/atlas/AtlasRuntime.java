package fr.tlc.atlas;
import com.mojang.serialization.MapCodec;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.levelgen.DensityFunction;
import net.minecraft.world.level.biome.BiomeSource;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Runtime codec only. No runtime edits, events, player handling, test probes or
 * world-specific content. All geographic fields are in versioned private data. */
@Mod("tlc_atlas")
public final class AtlasRuntime {
 private static final DeferredRegister<MapCodec<? extends DensityFunction>> TYPES =
     DeferredRegister.create(Registries.DENSITY_FUNCTION_TYPE,"tlc_atlas");
 private static final DeferredRegister<MapCodec<? extends BiomeSource>> BIOMES =
     DeferredRegister.create(Registries.BIOME_SOURCE,"tlc_atlas");
 static { TYPES.register("heightfield_v1",()->AtlasField.MAP_CODEC);TYPES.register("corridor_weight_v1",()->CorridorWeight.MAP_CODEC);BIOMES.register("author_surface_v1",()->AuthorSurfaceBiomeSource.CODEC); }
 public AtlasRuntime(IEventBus modBus){ TYPES.register(modBus); BIOMES.register(modBus); }
}
