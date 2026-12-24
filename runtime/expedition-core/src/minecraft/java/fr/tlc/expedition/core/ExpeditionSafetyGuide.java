package fr.tlc.expedition.core;

import java.util.HashSet;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.Commands;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.MessageArgument;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Optional native self-inspection and safety guide, no listener/auto-registration,
 * air model, buffs, control, damage, location, telemetry or progress. */
public final class ExpeditionSafetyGuide implements AutoCloseable {
    private static final String COMMAND="tlc-secours", ARGUMENT="tlc_safety_action";
    private static final int MAX_REQUESTERS=256;
    private static final Set<String> ACTIONS=Set.of("aide","plongee","terrain","urgence");
    private record Bound(ServerPlayer player,ServerGamePacketListenerImpl listener){
        @Override public String toString(){return "Bound[redacted]";}
    }
    private final ServerLevel level;
    private final MinecraftServer server;
    private boolean registered,closed;
    private CommandDispatcher<CommandSourceStack> registeredDispatcher;
    // Volatile request quota only; no persisted actor/air/gear/emergency state.
    private long requestTick=-1;
    private final Set<UUID> requested=new HashSet<>();

    /** Owner only: exact dedicated authenticated server/level, never a client choice. */
    public ExpeditionSafetyGuide(ServerLevel level){
        this.level=Objects.requireNonNull(level);server=level.getServer();
        if(!host())throw new IllegalStateException("safety guide scope refused");
    }
    private boolean host(){return !closed&&server.isSameThread()&&server.isDedicatedServer()
        &&server.usesAuthentication()&&server.enforceSecureProfile()&&server.getLevel(level.dimension())==level
        &&(!registered||(registeredDispatcher!=null&&registeredDispatcher==server.getCommands().getDispatcher()));}
    private boolean live(Bound b){
        if(!host()||b==null)return false;
        var p=b.player();var c=b.listener();
        return p!=null&&c!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.isAlive()
            &&p.serverLevel()==level&&p.connection==c&&c.player==p&&c.isAcceptingMessages()
            &&p.getGameProfile()!=null&&p.getUUID().equals(p.getGameProfile().getId())
            &&server.getPlayerList().getPlayer(p.getUUID())==p;
    }
    /** Must be called explicitly by a trusted future server owner. Never
     * registers automatically, replaces an existing literal or adds an event. */
    public void register(CommandDispatcher<CommandSourceStack> dispatcher){
        if(!host()||registered||dispatcher==null||dispatcher!=server.getCommands().getDispatcher()
            ||dispatcher.getRoot().getChild(COMMAND)!=null)throw new IllegalStateException("safety guide registration refused");
        dispatcher.register(Commands.literal(COMMAND)
            .then(Commands.argument(ARGUMENT,MessageArgument.message()).executes(this::execute)));
        registeredDispatcher=dispatcher;registered=true;
    }
    private boolean quota(UUID actor){
        long tick=level.getGameTime();
        if(tick<0||tick<requestTick)return false;
        if(tick!=requestTick){requested.clear();requestTick=tick;}
        return requested.size()<MAX_REQUESTERS&&requested.add(actor);
    }
    private int execute(CommandContext<CommandSourceStack> context){
        if(!host()||!registered||context==null)return 0;
        var source=context.getSource();
        if(source.getServer()!=server||source.getLevel()!=level)return 0;
        var actor=source.getPlayer();if(actor==null)return 0;
        var binding=new Bound(actor,actor.connection);
        if(!live(binding))return 0;
        var signed=source.getSigningContext().getArgument(ARGUMENT);
        if(signed==null||!signed.hasSignatureFrom(actor.getUUID()))return 0;
        String action=signed.signedContent();
        if(!ACTIONS.contains(action)||!quota(actor.getUUID()))return 0;
        final String result;
        try{
            result=switch(action){
                case "aide" -> "Secours et préparation (facultatif). Rien ne se déclenche.\n"
                    +"/"+COMMAND+" plongee : signes et équipement personnels Vanilla.\n"
                    +"/"+COMMAND+" terrain : protection contre quelques dangers Vanilla.\n"
                    +"/"+COMMAND+" urgence : matériel tenu et conseils de retour.";
                case "plongee" -> dive(actor);
                case "terrain" -> exposed(actor);
                case "urgence" -> emergency(actor);
                default -> throw new IllegalArgumentException("action");
            };
        }catch(RuntimeException|LinkageError refused){
            if(live(binding))actor.sendSystemMessage(Component.literal("Contrôle indisponible. Aucune protection confirmée."));
            return 0;
        }
        // No output to another listener/actor after sampling, no broadcasts.
        if(!live(binding))return 0;
        actor.sendSystemMessage(Component.literal(result));return 1;
    }
    private static String yes(boolean value){return value?"constaté":"non constaté";}
    private static boolean effect(ServerPlayer player,Holder<MobEffect> id){
        var instance=player.getEffect(id);
        return instance!=null&&(instance.isInfiniteDuration()||instance.getDuration()>0);
    }
    /** Exact enchantment on the selected worn piece, not an inventory scan,
     * not a prediction of enchantment behavior or of modded protection. */
    private static String enchant(ServerPlayer p,ItemStack worn,ResourceKey<Enchantment> key){
        var holder=p.registryAccess().registry(Registries.ENCHANTMENT).flatMap(reg->reg.getHolder(key));
        if(holder.isEmpty())return "non interprétable";
        int n=EnchantmentHelper.getItemEnchantmentLevel(holder.get(),worn);
        return n>0?"niveau "+n:"non constaté";
    }
    private static String dive(ServerPlayer p){
        var head=p.getItemBySlot(EquipmentSlot.HEAD);
        int air=p.getAirSupply(), max=p.getMaxAirSupply();
        // Vanilla tick counter only; negative air can occur after depletion.
        // Never translate this into time, breathable cabin, modded oxygen or
        // a safe dive depth. No position or surrounding-block query.
        String vanillaAir=max>0&&air<=max?(air<=0?"épuisé ou signal négatif":air+" / "+max):"non interprétable";
        return "Contrôle personnel — plongée (Vanilla, instantané)\n"
            +"Carapace de tortue portée : "+yes(head.is(Items.TURTLE_HELMET))+"\n"
            +"Respiration sur le casque : "+enchant(p,head,Enchantments.RESPIRATION)+"\n"
            +"Respiration aquatique active : "+yes(effect(p,MobEffects.WATER_BREATHING))+"\n"
            +"Force de conduit active : "+yes(effect(p,MobEffects.CONDUIT_POWER))+"\n"
            +"Vision nocturne active : "+yes(effect(p,MobEffects.NIGHT_VISION))+"\n"
            +"Compteur d'air Vanilla : "+vanillaAir+"\n"
            +"Ni autonomie, ni oxygène d'un sous-marin/espace, ni sécurité confirmée. Repérez un retour respirable avant de partir, restez à portée de votre binôme et revenez au moindre doute.";
    }
    private static String exposed(ServerPlayer p){
        var shoes=p.getItemBySlot(EquipmentSlot.FEET);
        return "Contrôle personnel — terrain exposé (Vanilla, instantané)\n"
            +"Bottes en cuir portées : "+yes(shoes.is(Items.LEATHER_BOOTS))+" (utile pour franchir la neige poudreuse, pas une immunité générale).\n"
            +"Chute amortie sur les bottes : "+enchant(p,shoes,Enchantments.FEATHER_FALLING)+"\n"
            +"Chute lente active : "+yes(effect(p,MobEffects.SLOW_FALLING))+"\n"
            +"Résistance au feu active : "+yes(effect(p,MobEffects.FIRE_RESISTANCE))+"\n"
            +"Ces protections ne garantissent pas le trajet. Évaluez le relief et choisissez d'abord un repli praticable ; aucun équipement n'est réputé protéger d'un danger moddé.";
    }
    private static boolean heldFood(ItemStack main,ItemStack off){
        return main.has(DataComponents.FOOD)||off.has(DataComponents.FOOD);
    }
    private static String emergency(ServerPlayer p){
        var main=p.getMainHandItem();var off=p.getOffhandItem();
        return "Contrôle personnel — urgence (Vanilla, instantané)\n"
            +"Bouclier tenu : "+yes(main.is(Items.SHIELD)||off.is(Items.SHIELD))+"\n"
            +"Composant nourriture dans un objet tenu : "+yes(heldFood(main,off))+"\n"
            +"Torche tenue : "+yes(main.is(Items.TORCH)||off.is(Items.TORCH))+"\n"
            +"Ceci ne décrit ni votre sac complet ni l'état des compagnons. En cas de doute, annoncez l'arrêt, cherchez un retour sûr, proposez une aide acceptée ; ne forcez pas quelqu'un à bouger.\n"
            +"Aucune balise, position, soin ou secours automatique n'est déclenché.";
    }

    @Override public void close(){
        if(!server.isSameThread())throw new IllegalStateException("safety guide owner thread required");
        closed=true;requested.clear();
        // The literal is inert until dispatcher replacement; no unregister race.
    }
}
