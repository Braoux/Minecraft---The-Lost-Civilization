package fr.tlc.atlas;

import java.util.List;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.util.KeyDispatchDataCodec;
import net.minecraft.world.level.levelgen.DensityFunction;

/** Immutable bounded field for the versioned atlas content. A field contributes only
 * to world creation; there is no block-edit or existing-world migration operation. */
public record AtlasField(String mode, int minX, int minZ, int spacing, int size,
                         int fade, List<Integer> heights) implements DensityFunction.SimpleFunction {
    public static final MapCodec<AtlasField> MAP_CODEC=RecordCodecBuilder.mapCodec(i->i.group(
        Codec.STRING.fieldOf("mode").forGetter(AtlasField::mode),
        Codec.INT.fieldOf("min_x").forGetter(AtlasField::minX),
        Codec.INT.fieldOf("min_z").forGetter(AtlasField::minZ),
        Codec.INT.fieldOf("spacing").forGetter(AtlasField::spacing),
        Codec.INT.fieldOf("size").forGetter(AtlasField::size),
        Codec.INT.fieldOf("fade").forGetter(AtlasField::fade),
        Codec.INT.listOf().fieldOf("heights").forGetter(AtlasField::heights)
    ).apply(i,AtlasField::new));
    public static final KeyDispatchDataCodec<AtlasField> CODEC=KeyDispatchDataCodec.of(MAP_CODEC);
    public AtlasField {
        if(!List.of("offset","weight","continents").contains(mode)||size<2||size>129||spacing<1||spacing>128||
           fade<1||fade>=spacing*(size-1)/2||Math.abs((long)minX)>1000000||Math.abs((long)minZ)>1000000||
           heights.size()!=size*size||heights.stream().anyMatch(y->y< -40||y>230)) throw new IllegalArgumentException("Invalid bounded TLC atlas height field");
        heights=List.copyOf(heights);
    }
    private static double clamp(double v,double lo,double hi){return Math.max(lo,Math.min(hi,v));}
    public double heightAt(int x,int z){
        double u=clamp(((long)x-minX)/(double)spacing,0,size-1);
        double v=clamp(((long)z-minZ)/(double)spacing,0,size-1);
        int i=Math.min(size-2,(int)Math.floor(u)),j=Math.min(size-2,(int)Math.floor(v));
        double a=u-i,b=v-j;
        return (1-b)*((1-a)*heights.get(j*size+i)+a*heights.get(j*size+i+1))+
            b*((1-a)*heights.get((j+1)*size+i)+a*heights.get((j+1)*size+i+1));
    }
    public double weightAt(int x,int z){
        double u=(long)x-minX,v=(long)z-minZ,span=(double)spacing*(size-1);
        double distance=Math.min(Math.min(u,span-u),Math.min(v,span-v));
        double t=clamp(distance/fade,0,1);
        return t*t*(3-2*t);
    }
    private static double continents(double h){
        // Near elevations matching sea level the climate continentalness moves
        // continuously through coast; it is still vanilla multi-noise selection.
        if(h<=63)return clamp(-0.15+(h-63)*0.024,-1.05,-0.15);
        return clamp(-0.15+(h-63)*0.012,-0.15,0.65);
    }
    @Override public double compute(DensityFunction.FunctionContext c){
        return switch(mode) {
            case "weight" -> weightAt(c.blockX(),c.blockZ());
            case "offset" -> (heightAt(c.blockX(),c.blockZ())+64)*3.0/384.0-1.5;
            case "continents" -> continents(heightAt(c.blockX(),c.blockZ()));
            default -> throw new IllegalStateException(mode);
        };
    }
    @Override public double minValue(){return mode.equals("weight")?0:-1.5;}
    @Override public double maxValue(){return mode.equals("weight")?1:1.5;}
    @Override public KeyDispatchDataCodec<? extends DensityFunction> codec(){return CODEC;}
}
