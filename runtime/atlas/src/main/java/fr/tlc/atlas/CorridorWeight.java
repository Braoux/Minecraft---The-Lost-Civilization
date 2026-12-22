package fr.tlc.atlas;
import java.util.List;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.util.KeyDispatchDataCodec;
import net.minecraft.world.level.levelgen.DensityFunction;
/** Density-weight codec: only a bounded influence, no terrain writes or permission. */
public record CorridorWeight(CorridorInfluence influence) implements DensityFunction.SimpleFunction {
 public static final MapCodec<CorridorWeight> MAP_CODEC=RecordCodecBuilder.mapCodec(i->i.group(
  Codec.INT.fieldOf("start_x").forGetter(x->x.influence().startX()),
  Codec.INT.fieldOf("axis_z").forGetter(x->x.influence().axisZ()),
  Codec.INT.listOf().fieldOf("heights").forGetter(x->x.influence().heights())
 ).apply(i,(x,z,h)->new CorridorWeight(new CorridorInfluence(x,z,h))));
 public static final KeyDispatchDataCodec<CorridorWeight> CODEC=KeyDispatchDataCodec.of(MAP_CODEC);
 public CorridorWeight{java.util.Objects.requireNonNull(influence);}
 @Override public double compute(DensityFunction.FunctionContext c){return influence.weightAt(c.blockX(),c.blockY(),c.blockZ());}
 @Override public double minValue(){return 0;}
 @Override public double maxValue(){return 1;}
 @Override public KeyDispatchDataCodec<? extends DensityFunction> codec(){return CODEC;}
}
