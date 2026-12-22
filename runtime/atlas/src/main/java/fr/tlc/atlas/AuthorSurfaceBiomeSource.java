package fr.tlc.atlas;
import java.util.*;import java.util.stream.Stream;import java.nio.charset.StandardCharsets;import java.security.MessageDigest;
import com.mojang.serialization.Codec;import com.mojang.serialization.MapCodec;import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.Holder;import net.minecraft.core.QuartPos;import net.minecraft.world.level.biome.*;
/** Candidate for new, explicitly authored worlds only. No chunk edits or migration.
 * The rectangular mask is an explicit neutral fixture designation, not a biome map.
 */
public final class AuthorSurfaceBiomeSource extends BiomeSource {
 private static final Set<String> ALLOWED=Set.of("minecraft:plains","minecraft:forest","minecraft:birch_forest","minecraft:taiga","minecraft:old_growth_spruce_taiga","minecraft:old_growth_pine_taiga","minecraft:meadow");
 public static final MapCodec<AuthorSurfaceBiomeSource> CODEC=RecordCodecBuilder.mapCodec(i->i.group(
  BiomeSource.CODEC.fieldOf("delegate").forGetter(b->b.delegate),
  Biome.CODEC.fieldOf("target").forGetter(b->b.target),
  AtlasField.MAP_CODEC.codec().fieldOf("height_field").forGetter(b->b.field),
  Codec.INT.fieldOf("min_x").forGetter(b->b.x0),Codec.INT.fieldOf("min_z").forGetter(b->b.z0),
  Codec.INT.fieldOf("max_x_exclusive").forGetter(b->b.x1),Codec.INT.fieldOf("max_z_exclusive").forGetter(b->b.z1),
  Codec.INT.fieldOf("fade").forGetter(b->b.fade),Codec.INT.fieldOf("seed").forGetter(b->b.seed),
  Codec.INT.fieldOf("vertical_uncertainty").forGetter(b->b.uncertainty),
  Codec.BOOL.fieldOf("author_dry_candidate").forGetter(b->b.dryCandidate),
  Codec.BOOL.fieldOf("fixture_mask_eligible").forGetter(b->b.eligible)
 ).apply(i,AuthorSurfaceBiomeSource::new));
 private final BiomeSource delegate;private final Holder<Biome> target;private final AtlasField field;
 private final int x0,z0,x1,z1,fade,seed,uncertainty;private final boolean dryCandidate,eligible;
 private final Map<Long,Integer> anchors;
 public AuthorSurfaceBiomeSource(BiomeSource delegate,Holder<Biome> target,AtlasField field,int x0,int z0,int x1,int z1,int fade,int seed,int uncertainty,boolean dryCandidate,boolean eligible){
  if(!(delegate instanceof MultiNoiseBiomeSource)||!field.mode().equals("offset")||!key(target).equals("minecraft:meadow")||Math.abs((long)x0)>1000000||Math.abs((long)z0)>1000000||Math.abs((long)x1)>1000000||Math.abs((long)z1)>1000000||fade<16||fade>128||x1-x0<2*fade+8||z1-z0<2*fade+8||x1-x0>512||z1-z0>512||uncertainty<0||uncertainty>3)throw new IllegalArgumentException("Invalid bounded author biome fixture");
  this.delegate=delegate;this.target=target;this.field=field;this.x0=x0;this.z0=z0;this.x1=x1;this.z1=z1;this.fade=fade;this.seed=seed;this.uncertainty=uncertainty;this.dryCandidate=dryCandidate;this.eligible=eligible;
  Map<Long,Integer> map=new HashMap<>();
  for(int x=Math.floorDiv(x0,32);x<=Math.floorDiv(x1,32)+1;x++)for(int z=Math.floorDiv(z0,32);z<=Math.floorDiv(z1,32)+1;z++)map.put(k(x,z),anchor(seed,x,z));
  anchors=Map.copyOf(map);
 }
 private static String key(Holder<Biome> h){return h.unwrapKey().map(k->k.location().toString()).orElse("");}
 private static long k(int x,int z){return ((long)x<<32)|(z&0xffffffffL);}
 private static int anchor(int seed,int x,int z){try{var b=MessageDigest.getInstance("SHA-256").digest((seed+":"+x+":"+z).getBytes(StandardCharsets.UTF_8));return ((b[0]&255)<<8)|(b[1]&255);}catch(Exception e){throw new IllegalStateException(e);}}
 private int noise(int x,int z){int i=Math.floorDiv(x,32),j=Math.floorDiv(z,32),u=Math.floorMod(x,32),v=Math.floorMod(z,32);return ((32-u)*(32-v)*anchors.get(k(i,j))+u*(32-v)*anchors.get(k(i+1,j))+(32-u)*v*anchors.get(k(i,j+1))+u*v*anchors.get(k(i+1,j+1)))/1024;}
 @Override protected MapCodec<? extends BiomeSource> codec(){return CODEC;}
 @Override protected Stream<Holder<Biome>> collectPossibleBiomes(){return dryCandidate&&eligible?Stream.concat(delegate.possibleBiomes().stream(),Stream.of(target)):delegate.possibleBiomes().stream();}
 @Override public Holder<Biome> getNoiseBiome(int qx,int qy,int qz,Climate.Sampler sampler){
  var nativeBiome=delegate.getNoiseBiome(qx,qy,qz,sampler);
  if(!dryCandidate||!eligible||!ALLOWED.contains(key(nativeBiome)))return nativeBiome;
  long lx=4L*qx,ly=4L*qy,lz=4L*qz;
  long edge=Math.min(Math.min(lx-x0,lz-z0),Math.min(x1-(lx+4),z1-(lz+4)))-4;
  if(edge<=0||lx<Integer.MIN_VALUE||lx>Integer.MAX_VALUE||lz<Integer.MIN_VALUE||lz>Integer.MAX_VALUE)return nativeBiome;
  int x=(int)lx,z=(int)lz;
  // Full target support inside the authored height field; predicted height is not real dry land.
  if(field.weightAt(x,z)<0.999||field.weightAt(x+3,z+3)<0.999)return nativeBiome;
  double lo=Double.POSITIVE_INFINITY,up=Double.NEGATIVE_INFINITY;for(int dx=0;dx<4;dx++)for(int dz=0;dz<4;dz++){double h=field.heightAt(x+dx,z+dz);lo=Math.min(lo,h);up=Math.max(up,h);}
  int low=(int)Math.floor(lo)-uncertainty,hi=(int)Math.ceil(up)+uncertainty;
  if(low<67||hi-low>6||ly<hi-8||ly+4>low+16)return nativeBiome;
  if(edge>=fade||edge*65535>=((long)fade)*noise(x,z))return target;
  return nativeBiome;
 }
}
