package fr.tlc.expedition.core;

import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.chunk.LevelChunk;

/** Inactive explicit owner material plan for the six #729 books. It does not
 * place, fill, reserve, give, authorize access or mutate a barrel or world.
 * No storage write/apply API: a future owner must prove safe atomic materialization. */
public final class CrewAirshipBriefingStock {
    private static final int CAPACITY=27, ITEMS=6;
    private CrewAirshipBriefingStock(){}

    /** Trusted server owner chooses exactly one reviewed fresh quay barrel.
     * The lineage and independent review receipt are caller authority inputs,
     * not inferred from present empty slots. This class rejects reuse of the
     * declared protected lineage but cannot authenticate historical provenance
     * without the owner's independent review/ledger. No client input. */
    public static final class ReviewedStock {
        private final ServerLevel level;
        private final BlockPos position;
        private final BarrelBlockEntity exactBarrel;
        private final UUID newLineage,protectedLineage;
        private final String reviewReceipt;
        public ReviewedStock(ServerLevel level,BlockPos position,BarrelBlockEntity exactBarrel,
                             UUID newLineage,UUID protectedLineage,String reviewReceipt){
            this.level=Objects.requireNonNull(level);this.position=Objects.requireNonNull(position).immutable();
            this.exactBarrel=Objects.requireNonNull(exactBarrel);
            this.newLineage=Objects.requireNonNull(newLineage);this.protectedLineage=Objects.requireNonNull(protectedLineage);
            if(newLineage.equals(protectedLineage)||reviewReceipt==null||!reviewReceipt.matches("[0-9a-f]{64}"))
                throw new IllegalArgumentException("briefing stock review refused");
            this.reviewReceipt=reviewReceipt;
        }
        @Override public String toString(){return "ReviewedStock[redacted]";}
    }
    /** Bounded immutable candidate only. No public handle to the world,
     * coordinates, lineage or actual barrel. Material slots return copies. */
    public static final class Plan {
        private final ReviewedStock review;
        private Plan(ReviewedStock review){this.review=review;}
        /** Fresh literal native components each call, never copies from any
         * retained material stack. ItemStack.copy can share mutable Component
         * values, so this plan never retains or exposes a material graph. */
        public List<CrewAirshipBriefing.BookSlot> books(){
            var fresh=CrewAirshipBriefing.proposedBriefingStock();
            if(!matches(fresh,CrewAirshipBriefing.proposedBriefingStock()))
                throw new IllegalStateException("briefing material refused");
            return List.copyOf(fresh);
        }
        /** Advisory re-check only, never permission or stock reservation. */
        public boolean stillEmpty(ReviewedStock ownerReview){
            try{return review==ownerReview&&emptyExact(review)
                &&matches(CrewAirshipBriefing.proposedBriefingStock(),CrewAirshipBriefing.proposedBriefingStock())
                &&emptyExact(review);}
            catch(RuntimeException|LinkageError refused){return false;}
        }
        @Override public String toString(){return "Plan[briefing material only]";}
    }

    /** The only world inspection is the exact caller-provided loaded chunk
     * and native identity at the reviewed position; no chunk load/generation
     * or getBlockEntity(CHECK), which can promote pending NBT. */
    private static LevelChunk exactLoaded(ReviewedStock r){
        if(r==null||r.newLineage.equals(r.protectedLineage)||!r.reviewReceipt.matches("[0-9a-f]{64}"))return null;
        ServerLevel level=r.level;MinecraftServer server=level.getServer();
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level)return null;
        var pos=r.position;var barrel=r.exactBarrel;
        if(level.isOutsideBuildHeight(pos))return null;
        int x=pos.getX()>>4,z=pos.getZ()>>4;
        var chunk=level.getChunkSource().getChunkNow(x,z);
        if(chunk==null||chunk.getLevel()!=level||chunk.getPos().x!=x||chunk.getPos().z!=z
            ||barrel.getClass()!=BarrelBlockEntity.class||barrel.getType()!=BlockEntityType.BARREL
            ||barrel.isRemoved()||barrel.getLevel()!=level||!pos.equals(barrel.getBlockPos())
            ||chunk.getBlockEntities().get(pos)!=barrel)return null;
        var state=chunk.getBlockState(pos);
        if(!state.is(Blocks.BARREL)||state.getValue(BarrelBlock.OPEN)||!state.equals(barrel.getBlockState()))return null;
        if(barrel.getContainerSize()!=CAPACITY||barrel.getLootTable()!=null||barrel.getLootTableSeed()!=0L)return null;
        return chunk;
    }
    private static boolean emptyExact(ReviewedStock review){
        var chunk=exactLoaded(review);if(chunk==null)return false;
        // RandomizableContainerBlockEntity.getItem invokes unpackLootTable.
        // On this exact vanilla barrel, the null-table gate above prevents
        // native loot generation. No setItem/getBlockEntity creation call.
        for(int i=0;i<CAPACITY;i++){
            if(review.exactBarrel.getLootTable()!=null||!review.exactBarrel.getItem(i).isEmpty())return false;
        }
        return exactLoaded(review)==chunk;
    }
    private static boolean matches(List<CrewAirshipBriefing.BookSlot> first,List<CrewAirshipBriefing.BookSlot> second){
        if(first==null||second==null||first.size()!=ITEMS||second.size()!=ITEMS)return false;
        for(int i=0;i<ITEMS;i++){
            var a=first.get(i);var b=second.get(i);
            if(a==null||b==null||a.slot()!=i||b.slot()!=i)return false;
            ItemStack x=a.stack(),y=b.stack();
            if(x.getCount()!=1||y.getCount()!=1||!ItemStack.matches(x,y))return false;
            if(i<5){
                if(!x.is(Items.WRITTEN_BOOK)||x.get(DataComponents.WRITTEN_BOOK_CONTENT)==null
                    ||x.get(DataComponents.WRITABLE_BOOK_CONTENT)!=null)return false;
            }else if(!x.is(Items.WRITABLE_BOOK)||x.get(DataComponents.WRITABLE_BOOK_CONTENT)==null
                ||x.get(DataComponents.WRITTEN_BOOK_CONTENT)!=null)return false;
        }
        return true;
    }
    /** Checks exactly six candidate items via the existing #729 factory,
     * independently repeats its material description for exact native
     * equality, and revalidates the currently empty 27-slot inventory.
     * No plan is an occupancy claim for the past or a write permission. */
    public static Optional<Plan> prepare(ReviewedStock review){
        try{
            if(!emptyExact(review))return Optional.empty();
            var first=CrewAirshipBriefing.proposedBriefingStock();
            var second=CrewAirshipBriefing.proposedBriefingStock();
            // The second description is in memory only, never an issued item.
            if(!matches(first,second)||!emptyExact(review))return Optional.empty();
            return Optional.of(new Plan(review));
        }catch(RuntimeException|LinkageError refused){return Optional.empty();}
    }
}
