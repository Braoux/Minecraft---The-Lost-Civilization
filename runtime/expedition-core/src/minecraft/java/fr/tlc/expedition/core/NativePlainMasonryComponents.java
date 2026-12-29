package fr.tlc.expedition.core;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.mojang.serialization.JsonOps;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.RegistryOps;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.enchantment.ItemEnchantments;

/** Inactive private fingerprint codec candidate for exact plain masonry only.
 * No inventory/world reads, ledger/receipt, transport classification or authority. */
final class NativePlainMasonryComponents implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    static final String DOMAIN="tlc-native-default-masonry-components-v1";
    private static final int MAX_CHARS=4096, MAX_NODES=128, MAX_DEPTH=8;
    private static Map<String,DataComponentType<?>> types(){return Map.of(
        "minecraft:max_stack_size",DataComponents.MAX_STACK_SIZE,
        "minecraft:lore",DataComponents.LORE,
        "minecraft:enchantments",DataComponents.ENCHANTMENTS,
        "minecraft:repair_cost",DataComponents.REPAIR_COST,
        "minecraft:attribute_modifiers",DataComponents.ATTRIBUTE_MODIFIERS,
        "minecraft:rarity",DataComponents.RARITY);}
    private final MinecraftServer server;
    private final Thread lane;
    private final RegistryAccess.Frozen registry;
    private final String runtimePin,registryPin;
    private final long ownerEpoch;
    private boolean closed,sampling;
    /** The future owner must independently attest loaded code/runtime AND
     * current effective registry/default-component identity. Pins supplied by
     * that owner are not computed or authenticated by this class. */
    NativePlainMasonryComponents(MinecraftServer server,RegistryAccess.Frozen independentlyAttestedRegistry,
            String independentlyAttestedRuntimePin,String independentlyAttestedRegistryPin,long independentlyAttestedOwnerEpoch){
        this.server=Objects.requireNonNull(server);lane=Thread.currentThread();
        registry=Objects.requireNonNull(independentlyAttestedRegistry);
        runtimePin=independentlyAttestedRuntimePin;registryPin=independentlyAttestedRegistryPin;ownerEpoch=independentlyAttestedOwnerEpoch;
        if(!ACTIVATION||ownerEpoch<0||!pin(runtimePin)||!pin(registryPin)||!live())throw new IllegalArgumentException("component scope");
    }
    private static boolean pin(String s){return s!=null&&s.matches("[a-f0-9]{64}")&&!s.equals("0".repeat(64));}
    private static void need(boolean yes){if(!yes)throw new IllegalStateException("component fingerprint refused");}
    private boolean live(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.registryAccess()!=registry){closed=true;return false;}
            return true;
        }catch(RuntimeException|LinkageError failure){closed=true;return false;}
    }
    private static boolean exactItem(Item item,String name){
        var k=ResourceLocation.fromNamespaceAndPath("minecraft",name);
        return k.equals(BuiltInRegistries.ITEM.getKey(item))&&BuiltInRegistries.ITEM.getOptional(k).orElse(null)==item;
    }
    private static boolean masonry(Item item){
        return (item==Items.STONE&&exactItem(item,"stone"))||(item==Items.COBBLESTONE&&exactItem(item,"cobblestone"))
            ||(item==Items.STONE_BRICKS&&exactItem(item,"stone_bricks"))||(item==Items.POLISHED_ANDESITE&&exactItem(item,"polished_andesite"));
    }
    private static void exactTypes(Map<String,DataComponentType<?>> types){
        for(var e:types.entrySet()){
            var key=ResourceLocation.parse(e.getKey());var t=e.getValue();
            need(!t.isTransient()&&key.equals(BuiltInRegistries.DATA_COMPONENT_TYPE.getKey(t))
                &&BuiltInRegistries.DATA_COMPONENT_TYPE.getOptional(key).orElse(null)==t);
        }
        need(Set.copyOf(types.values()).size()==types.size());
    }
    private static boolean exactValue(Object actual,Object expected){
        return actual!=null&&actual.getClass()==expected.getClass()&&expected.equals(actual);
    }
    /** Reject every added, removed, transient, or non-vanilla-default component;
     * DataComponentMap.CODEC by itself omits transient values. */
    private static boolean plain(DataComponentMap m,Map<String,DataComponentType<?>> types){
        return m!=null&&m.size()==types.size()&&m.keySet().equals(Set.copyOf(types.values()))
            &&exactValue(m.get(DataComponents.MAX_STACK_SIZE),64)
            &&exactValue(m.get(DataComponents.LORE),ItemLore.EMPTY)
            &&exactValue(m.get(DataComponents.ENCHANTMENTS),ItemEnchantments.EMPTY)
            &&exactValue(m.get(DataComponents.REPAIR_COST),0)
            &&exactValue(m.get(DataComponents.ATTRIBUTE_MODIFIERS),ItemAttributeModifiers.EMPTY)
            &&exactValue(m.get(DataComponents.RARITY),Rarity.COMMON);
    }
    /** Canonical JSON projection of actual codec output, bounded and strict.
     * Only the known six names and simple native empty/default payload shapes
     * are admitted. No general NBT/component serialization or arbitrary strings. */
    private static String canonical(JsonElement tree,Map<String,DataComponentType<?>> types){
        need(tree!=null&&tree.isJsonObject()&&tree.getAsJsonObject().keySet().equals(types.keySet()));
        var out=new StringBuilder();int[] nodes={0};
        append(tree,out,nodes,0);need(out.length()<=MAX_CHARS);return out.toString();
    }
    private static void quote(String s,StringBuilder out){
        need(s!=null&&s.length()<=128&&s.matches("[A-Za-z0-9_:.+/\\-]*"));out.append('"').append(s).append('"');
    }
    private static void append(JsonElement v,StringBuilder out,int[] nodes,int depth){
        need(v!=null&&depth<=MAX_DEPTH&&++nodes[0]<=MAX_NODES&&out.length()<=MAX_CHARS);
        if(v.isJsonObject()){
            JsonObject obj=v.getAsJsonObject();need(obj.size()<=16);var entries=new TreeMap<String,JsonElement>();
            for(var e:obj.entrySet())need(entries.put(e.getKey(),e.getValue())==null);
            out.append('{');boolean first=true;
            for(var e:entries.entrySet()){if(!first)out.append(',');first=false;quote(e.getKey(),out);out.append(':');append(e.getValue(),out,nodes,depth+1);}out.append('}');
        }else if(v.isJsonArray()){
            var a=v.getAsJsonArray();need(a.size()<=16);out.append('[');boolean first=true;
            for(var e:a){if(!first)out.append(',');first=false;append(e,out,nodes,depth+1);}out.append(']');
        }else if(v.isJsonPrimitive()){
            var p=v.getAsJsonPrimitive();
            if(p.isBoolean())out.append(p.getAsBoolean()?"true":"false");
            else if(p.isNumber()){String n=p.getAsString();need(n.matches("0|[1-9][0-9]{0,2}"));out.append(n);}
            else if(p.isString())quote(p.getAsString(),out);
            else need(false);
        }else need(false);
        need(out.length()<=MAX_CHARS);
    }
    private String encode(DataComponentMap m,Map<String,DataComponentType<?>> types){
        var ops=RegistryOps.create(JsonOps.INSTANCE,registry);
        var encoded=DataComponentMap.CODEC.encodeStart(ops,m).result().orElseThrow();
        String a=canonical(encoded,types);
        var decoded=DataComponentMap.CODEC.parse(ops,encoded).result().orElseThrow();
        need(plain(decoded,types));
        String b=canonical(DataComponentMap.CODEC.encodeStart(ops,decoded).result().orElseThrow(),types);
        need(a.equals(b));return a;
    }
    record Fingerprint(String domain,String digest){
        Fingerprint { if(!DOMAIN.equals(domain)||!pin(digest))throw new IllegalArgumentException("fingerprint"); }
        @Override public String toString(){return "ComponentFingerprint[redacted]";}
    }
    /** Narrow composition guard: same actual server/lane and independent
     * owner epoch. It cannot grant an observation or authenticate the pins. */
    boolean matchesScope(MinecraftServer expectedServer,long expectedOwnerEpoch){
        return ACTIVATION&&Thread.currentThread()==lane&&!sampling&&server==expectedServer
            &&ownerEpoch==expectedOwnerEpoch&&live();
    }

    /** Synchronously consumed transient observed stack from the future exact
     * owner, never from a client or retained after return. Runtime/registry
     * provenance remains independently gated; no stock or operation claim. */
    Optional<Fingerprint> fingerprint(ItemStack stack,long expectedOwnerEpoch){
        if(Thread.currentThread()!=lane||closed||!ACTIVATION||sampling||stack==null||expectedOwnerEpoch!=ownerEpoch)return Optional.empty();
        sampling=true;
        try{
            if(!live()||stack.isEmpty()||!masonry(stack.getItem())||stack.getMaxStackSize()!=64||!stack.getComponentsPatch().isEmpty())return Optional.empty();
            var types=types();exactTypes(types);Item item=stack.getItem();
            DataComponentMap prototype=item.components(),effective=stack.getComponents();
            if(!plain(prototype,types)||!plain(effective,types))return Optional.empty();
            // Actual effective map, not the expected constant or an item name/count.
            String encoded=encode(effective,types),defaults=encode(prototype,types);
            if(!live()||stack.getItem()!=item||!stack.getComponentsPatch().isEmpty()
                ||item.components()!=prototype||!plain(stack.getComponents(),types)||!plain(prototype,types)
                ||!encoded.equals(defaults)||!encoded.equals(encode(stack.getComponents(),types)))return Optional.empty();
            if(!live()||stack.getItem()!=item||!masonry(item)||stack.isEmpty()||stack.getMaxStackSize()!=64
                ||!stack.getComponentsPatch().isEmpty()||item.components()!=prototype
                ||!plain(stack.getComponents(),types)||!plain(prototype,types))return Optional.empty();
            exactTypes(types);
            // All fields ASCII and framed; literal domain changes by schema, not by input.
            String framed=DOMAIN+"\n"+runtimePin+"\n"+registryPin+"\n"+encoded+"\n";
            return Optional.of(new Fingerprint(DOMAIN,HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(framed.getBytes(StandardCharsets.US_ASCII)))));
        }catch(RuntimeException|LinkageError|NoSuchAlgorithmException failure){closed=true;return Optional.empty();}
        finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
