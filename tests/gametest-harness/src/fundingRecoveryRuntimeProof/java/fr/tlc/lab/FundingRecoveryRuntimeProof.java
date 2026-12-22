package fr.tlc.lab;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import fr.tlc.expedition.core.*;
import static fr.tlc.expedition.core.WorkFundingLedger.*;
import static fr.tlc.expedition.core.WorkFundingSavedData.*;
import static fr.tlc.expedition.core.FundingTransferRecovery.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.*;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

/** Test-only proof of clean persisted cuts, not crash recovery or receipt authority. */
@EventBusSubscriber(modid="tlc_gametest")
public final class FundingRecoveryRuntimeProof {
    private static final String P="tlc.qa.fundingRecovery.", LEVEL="tlc-funding-recovery-world";
    private static final long SEED=424244L;
    private static final UUID WORLD=id(1), WALLET=id(2), ESCROW=id(3);
    private static final String DIM="minecraft:overworld", ITEM="minecraft:stone", JOURNAL="tlc_recovery_intent_158";
    private static final String COMPONENTS="a".repeat(64), WITNESS="b".repeat(64);
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    private static final BlockPos S=new BlockPos(2,64,2), T=new BlockPos(5,64,2), MARK=new BlockPos(3,64,3);
    private static boolean entered;
    private enum Cut { BEFORE, PARTIAL, COMPLETE, AFTER, RECEIPT_ONLY }
    private static UUID id(long n){return new UUID(0x158,n);}
    private static void must(boolean yes){if(!yes)throw new IllegalStateException("recovery fixture invariant");}

    @SubscribeEvent public static void onStarted(ServerStartedEvent event){
        String mode=System.getProperty(P+"mode");
        if(mode==null||entered)return;
        entered=true;
        if(!(event.getServer() instanceof DedicatedServer server)){
            System.out.println("TLC_FUNDING_RECOVERY REFUSED");return;
        }
        Path world; Cut cut;
        try{
            String selected=System.getProperty(P+"case", "");
            cut=switch(selected){case "before"->Cut.BEFORE;case "partial"->Cut.PARTIAL;case "after"->Cut.AFTER;case "complete"->Cut.COMPLETE;case "receipt_only"->Cut.RECEIPT_ONLY;
                default->throw new IllegalArgumentException("fixture case");};
            world=guard(server,mode,selected);
        }catch(IOException|RuntimeException e){System.out.println("TLC_FUNDING_RECOVERY REFUSED");return;}
        try{
            if(mode.equals("stage")){
                stage(server.overworld(),world,cut);
                System.out.println("TLC_FUNDING_RECOVERY STAGED_"+cut.name());
            }else{
                var decision=observe(server.overworld(),world,cut);
                var expected=switch(cut){case BEFORE->Decision.BEFORE_NO_RECEIPT_REVIEW;
                    case PARTIAL->Decision.PARTIAL_PHYSICAL_QUARANTINE;
                    case AFTER->Decision.AFTER_WITH_RECEIPT_MATCH;case COMPLETE->Decision.AFTER_NO_RECEIPT_RECONCILE;
                    case RECEIPT_ONLY->Decision.BEFORE_WITH_RECEIPT_QUARANTINE;};
                must(decision==expected);
                System.out.println("TLC_FUNDING_RECOVERY OBSERVED_"+decision.name());
            }
        }catch(IOException|RuntimeException e){System.out.println("TLC_FUNDING_RECOVERY FAILED");}
        finally{server.halt(false);}
    }

    private static Path guard(DedicatedServer server,String mode,String cut)throws IOException{
        must(Set.of("stage","observe").contains(mode)&&server.isSameThread());
        var props=server.getProperties();var players=server.getPlayerList();
        must(LEVEL.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
             &&props.serverPort==0&&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
             &&server.usesAuthentication()&&players.isUsingWhitelist()&&players.getPlayers().isEmpty()
             &&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
             &&server.overworld().getSeed()==SEED&&DIM.equals(server.overworld().dimension().location().toString()));
        String nonce=System.getProperty(P+"nonce", ""), value=System.getProperty(P+"root", "");
        must(nonce.matches("[0-9a-f]{32}")&&!value.isEmpty()&&value.length()<=1024);
        Path root=Path.of(value);
        must(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName()!=null
             &&root.getFileName().toString().equals("tlc-funding-recovery-"+nonce));
        Path marker=root.resolve(".tlc-funding-recovery");
        byte[] expected=("TLC_FUNDING_RECOVERY_V1\n"+nonce+"\n"+cut+"\n").getBytes(StandardCharsets.US_ASCII);
        must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS));
        try(var in=Files.newInputStream(marker,LinkOption.NOFOLLOW_LINKS)){
            must(Arrays.equals(expected,in.readNBytes(expected.length+1)));
        }
        Path selected=root.resolve(LEVEL);
        must(server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(selected)
             &&selected.toRealPath().equals(selected));
        Path data=selected.resolve("data");
        must(Files.isDirectory(data,LinkOption.NOFOLLOW_LINKS)&&data.toRealPath().equals(data));
        return selected;
    }

    private static Plan plan(){return new Plan(id(4),"c".repeat(64),Map.of(ITEM,1));}
    private static Intent intent(Plan p){
        var base=WorldFundingRegistry.open(WORLD).provision(WORLD,0,DIM,p);
        var before=new Physical(WORLD,DIM,new Slot(WALLET,0,64,ITEM,COMPONENTS,5),
            new Slot(ESCROW,0,64,null,null,0),WITNESS);
        return FundingTransferRecovery.deposit(base,before,p,new Deposit(id(5),p.workId(),p.exactDigest(),id(6),ITEM,1));
    }
    private static Expected expected(WorldFundingRegistry r,Plan p){
        return new Expected(new Scope(WORLD,DIM),p,r.revision(),r.works().get(p.workId()).ledger());
    }
    private static WorldFundingRegistry registry(WorkFundingSavedData d){
        var s=d.snapshot();
        return new WorldFundingRegistry(s.scope().world(),s.revision(),
            Map.of(s.ledger().plan().workId(),new WorldFundingRegistry.Entry(s.scope().dimension(),s.ledger())));
    }

    private static CompoundTag journal(Plan p,Intent i){
        var t=new CompoundTag();t.putInt("version",1);t.putString("kind","synthetic_requested_deposit");
        t.putString("world",WORLD.toString());t.putString("dimension",DIM);t.putString("work",p.workId().toString());
        t.putString("plan",p.exactDigest());t.putString("receipt",i.receiptId().toString());t.putString("contributor",id(6).toString());
        t.putLong("baseRevision",i.base().revision());t.putLong("candidateRevision",i.candidate().revision());
        t.putString("source",WALLET.toString());t.putString("destination",ESCROW.toString());
        t.putIntArray("positions",new int[]{S.getX(),S.getY(),S.getZ(),T.getX(),T.getY(),T.getZ(),MARK.getX(),MARK.getY(),MARK.getZ()});
        t.putInt("slot",0);t.putInt("capacity",64);t.putInt("amount",1);t.putString("item",ITEM);
        t.putString("components",COMPONENTS);t.putString("witness",WITNESS);
        t.putIntArray("before_after",new int[]{5,0,4,1});return t;
    }
    private static final class Journal extends SavedData {
        final CompoundTag value;
        Journal(CompoundTag v,boolean fresh){value=v.copy();setDirty(fresh);}
        static Factory<Journal> existing(CompoundTag checked){
            return new Factory<>(()->{throw new IllegalStateException("no journal fallback");},(raw,reg)->{
                if(!checked.equals(raw))throw new IllegalArgumentException("unexpected journal");
                return new Journal(raw,false);
            });
        }
        @Override public CompoundTag save(CompoundTag fresh,HolderLookup.Provider p){
            must(fresh.getAllKeys().isEmpty());return value.copy();
        }
    }

    private static boolean loaded(ServerLevel l){
        return l.hasChunkAt(S)&&l.hasChunkAt(S.below())&&l.hasChunkAt(T)&&l.hasChunkAt(T.below())&&l.hasChunkAt(MARK);
    }
    private static boolean exact(ServerLevel l,BlockPos p,Block b){return l.getBlockState(p)==b.defaultBlockState();}
    private static ItemStack stone(int n){return n==0?ItemStack.EMPTY:new ItemStack(Items.STONE,n);}
    private static boolean stack(ItemStack a,ItemStack b){return a.isEmpty()?b.isEmpty():!b.isEmpty()
        &&a.getCount()==b.getCount()&&ItemStack.isSameItemSameComponents(a,b);}
    private static Slot slot(BarrelBlockEntity b,UUID anchor){
        ItemStack s=b.getItem(0);int cap=b.getMaxStackSize(stone(1)),n=s.getCount();
        if(cap!=64||n<0||n>cap||!s.isEmpty()&&!ItemStack.isSameItemSameComponents(s,stone(1)))return null;
        return new Slot(anchor,0,cap,n==0?null:ITEM,n==0?null:COMPONENTS,n);
    }
    private static boolean rest(BarrelBlockEntity b,ItemStack expected){
        if(b.getContainerSize()!=27||!stack(b.getItem(1),expected))return false;
        for(int n=2;n<27;n++)if(!b.getItem(n).isEmpty())return false;
        return true;
    }
    private static Physical physical(ServerLevel l){
        if(!l.getServer().isSameThread()||!loaded(l)||!exact(l,S,Blocks.BARREL)||!exact(l,T,Blocks.BARREL)||
           !(l.getBlockEntity(S) instanceof BarrelBlockEntity a)||
           !(l.getBlockEntity(T) instanceof BarrelBlockEntity b)||a==b||a.getLootTable()!=null||b.getLootTable()!=null)return null;
        Slot x=slot(a,WALLET),y=slot(b,ESCROW);if(x==null||y==null)return null;
        boolean witness=exact(l,S.below(),Blocks.STONE)&&exact(l,T.below(),Blocks.STONE)&&exact(l,MARK,Blocks.GOLD_BLOCK)
            &&rest(a,new ItemStack(Items.DIRT,2))&&rest(b,new ItemStack(Items.COBBLESTONE,3));
        return new Physical(WORLD,l.dimension().location().toString(),x,y,witness?WITNESS:"0".repeat(64));
    }
    private static byte[] nativeBytes(Path path)throws IOException{
        must(Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS));
        byte[] raw;
        try(var in=Files.newInputStream(path,LinkOption.NOFOLLOW_LINKS)){raw=in.readNBytes(131073);}
        must(raw.length>0&&raw.length<=131072);
        var root=NbtIo.readCompressed(new java.io.ByteArrayInputStream(raw),NbtAccounter.create(4_194_304L));
        must(root.contains("data",Tag.TAG_COMPOUND));
        return raw;
    }
    private static void stage(ServerLevel l,Path world,Cut cut)throws IOException{
        var p=plan();var i=intent(p);var storage=l.getDataStorage();String key=fileKey(p);
        var jf=world.resolve("data").resolve(JOURNAL+".dat");var lf=world.resolve("data").resolve(key+".dat");
        must(Files.notExists(jf,LinkOption.NOFOLLOW_LINKS)&&Files.notExists(lf,LinkOption.NOFOLLOW_LINKS)&&loaded(l));
        must(storage.get(Journal.existing(journal(p,i)),JOURNAL)==null&&storage.get(existingOnly(expected(i.base(),p)),key)==null);
        for(var at:List.of(S,S.below(),T,T.below(),MARK))must(exact(l,at,Blocks.AIR));
        must(l.setBlock(S.below(),Blocks.STONE.defaultBlockState(),FLAGS));
        must(l.setBlock(T.below(),Blocks.STONE.defaultBlockState(),FLAGS));
        must(l.setBlock(S,Blocks.BARREL.defaultBlockState(),FLAGS));
        must(l.setBlock(T,Blocks.BARREL.defaultBlockState(),FLAGS));
        must(l.setBlock(MARK,Blocks.GOLD_BLOCK.defaultBlockState(),FLAGS));
        must(l.getBlockEntity(S) instanceof BarrelBlockEntity&&l.getBlockEntity(T) instanceof BarrelBlockEntity);
        var a=(BarrelBlockEntity)l.getBlockEntity(S);var b=(BarrelBlockEntity)l.getBlockEntity(T);
        a.setItem(0,stone(5));a.setItem(1,new ItemStack(Items.DIRT,2));
        b.setItem(1,new ItemStack(Items.COBBLESTONE,3));a.setChanged();b.setChanged();
        must(i.before().equals(physical(l)));
        var base=expected(i.base(),p);
        storage.set(JOURNAL,new Journal(journal(p,i),true));
        storage.set(key,create(new Snapshot(base.scope(),base.revision(),base.knownLedger()),base));
        flush(l);
        byte[] preJournal=nativeBytes(jf), preLedger=nativeBytes(lf);
        if(cut!=Cut.BEFORE&&cut!=Cut.RECEIPT_ONLY){a.setItem(0,stone(4));a.setChanged();}
        if(cut==Cut.AFTER||cut==Cut.COMPLETE){
            b.setItem(0,stone(1));b.setChanged();
            must(i.after().equals(physical(l)));
        }
        if(cut==Cut.AFTER||cut==Cut.RECEIPT_ONLY){
            var post=expected(i.candidate(),p);
            storage.set(key,create(new Snapshot(post.scope(),post.revision(),post.knownLedger()),post));
        }
        if(cut==Cut.RECEIPT_ONLY)must(i.before().equals(physical(l)));
        if(cut==Cut.PARTIAL){
            var observed=physical(l);must(observed!=null&&observed.source().count()==4&&observed.destination().count()==0
                  &&classify(i,i.base(),observed)==Decision.PARTIAL_PHYSICAL_QUARANTINE);
        }
        flush(l);
        must(Arrays.equals(preJournal,nativeBytes(jf)));
        must(Arrays.equals(preLedger,nativeBytes(lf))==(!(cut==Cut.AFTER||cut==Cut.RECEIPT_ONLY)));
    }
    private static Decision observe(ServerLevel l,Path world,Cut cut)throws IOException{
        var p=plan();var i=intent(p);var storage=l.getDataStorage();String key=fileKey(p);
        var jf=world.resolve("data").resolve(JOURNAL+".dat");var lf=world.resolve("data").resolve(key+".dat");
        byte[] preJournal,preLedger;
        try{preJournal=nativeBytes(jf);preLedger=nativeBytes(lf);}
        catch(IOException|RuntimeException missingOrMalformed){return Decision.UNKNOWN_QUARANTINE;}
        CompoundTag checked=journal(p,i);
        Journal stored=storage.get(Journal.existing(checked),JOURNAL);
        Decision decision=Decision.UNKNOWN_QUARANTINE;
        if(stored!=null&&!stored.isDirty()&&stored.value.equals(checked)){
            var want=expected((cut==Cut.AFTER||cut==Cut.RECEIPT_ONLY)?i.candidate():i.base(),p);
            WorkFundingSavedData actual=null;
            try{actual=requireExisting(storage,want);}catch(IllegalStateException unavailable){/* fail closed */}
            if(actual!=null&&!actual.isDirty())decision=classify(i,registry(actual),physical(l));
        }
        must(Arrays.equals(preJournal,nativeBytes(jf))&&Arrays.equals(preLedger,nativeBytes(lf)));
        return decision;
    }
    private static void flush(ServerLevel l){
        must(l.getServer().saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
    }
}
