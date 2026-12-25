package fr.tlc.expedition.core;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.DigestOutputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Objects;
import java.util.TreeMap;
import java.util.UUID;
import static fr.tlc.expedition.core.FundingTransferRecovery.*;
import static fr.tlc.expedition.core.WorkFundingLedger.*;

/**
 * Canonical, bounded representation of the existing hypothetical transfer
 * intent. No I/O beyond memory, authority, actual receipt, allocation of
 * inventory, store, journal, replay, physical transfer or world mutation.
 * Intended only for a trusted private owner with an independent durable
 * commitment and independently reconciled exact registry/deposit witness.
 */
public final class FundingTransferIntentCodec {
    private FundingTransferIntentCodec() {}
    private static final int MAGIC=0x544C4649; // TLFI
    private static final int VERSION=1;
    public static final int MAX_BYTES=4096;

    private static void need(boolean yes){if(!yes)throw refused();}
    private static IllegalArgumentException refused(){return new IllegalArgumentException("funding intent refused");}
    private static boolean pin(String digest){return digest!=null&&digest.matches("[0-9a-f]{64}");}
    private static MessageDigest sha(){
        try{return MessageDigest.getInstance("SHA-256");}
        catch(NoSuchAlgorithmException unavailable){throw new IllegalStateException("funding digest unavailable");}
    }
    private static void uuid(DataOutputStream out,UUID v)throws IOException{
        out.writeLong(v.getMostSignificantBits());out.writeLong(v.getLeastSignificantBits());
    }
    private static UUID uuid(DataInputStream in)throws IOException{return new UUID(in.readLong(),in.readLong());}
    /** Existing ids and pins are ASCII; check field length before allocation,
     * and reject alternate encodings instead of invoking unbounded readUTF. */
    private static String ascii(DataInputStream in,int max)throws IOException{
        int length=in.readUnsignedShort();need(length>0&&length<=max);
        byte[] bytes=in.readNBytes(length);need(bytes.length==length);
        for(byte b:bytes)need(b>=0x20&&b<=0x7e);
        return new String(bytes,StandardCharsets.US_ASCII);
    }
    private static void slot(DataOutputStream out,Slot s)throws IOException{
        uuid(out,s.containerId());out.writeInt(s.index());out.writeInt(s.capacity());out.writeInt(s.count());
        if(s.count()>0){out.writeUTF(s.item());out.writeUTF(s.componentsDigest());}
    }
    private static Slot slot(DataInputStream in)throws IOException{
        UUID id=uuid(in);int index=in.readInt(),capacity=in.readInt(),count=in.readInt();
        need(count>=0&&count<=64);
        return new Slot(id,index,capacity,count==0?null:ascii(in,128),count==0?null:ascii(in,64),count);
    }
    private static void physical(DataOutputStream out,Physical v)throws IOException{
        uuid(out,v.worldId());out.writeUTF(v.dimension());slot(out,v.source());
        slot(out,v.destination());out.writeUTF(v.witnessDigest());
    }
    private static Physical physical(DataInputStream in)throws IOException{
        return new Physical(uuid(in),ascii(in,128),slot(in),slot(in),ascii(in,64));
    }

    private static void depositReceipt(DataOutputStream out,Deposit d)throws IOException{
        uuid(out,d.receiptId());uuid(out,d.workId());out.writeUTF(d.planDigest());
        uuid(out,d.contributor());out.writeUTF(d.item());out.writeInt(d.amount());
    }
    private static Deposit depositReceipt(DataInputStream in)throws IOException{
        return new Deposit(uuid(in),uuid(in),ascii(in,64),uuid(in),ascii(in,128),in.readInt());
    }
    private static void returnReceipt(DataOutputStream out,ReturnReceipt r)throws IOException{
        uuid(out,r.receiptId());uuid(out,r.workId());out.writeUTF(r.planDigest());uuid(out,r.depositId());
        uuid(out,r.contributor());out.writeUTF(r.item());out.writeInt(r.amount());
    }
    private static ReturnReceipt returnReceipt(DataInputStream in)throws IOException{
        return new ReturnReceipt(uuid(in),uuid(in),ascii(in,64),uuid(in),uuid(in),ascii(in,128),in.readInt());
    }

    /** Streaming full semantic commitment, domain-separated and deterministic.
     * Hashes every existing registry field; never serializes a second ledger
     * into the intent or treats revision alone as identity. Model bounds
     * already cap the number of orders, receipts, lengths and material units. */
    private static String registryCommitment(WorldFundingRegistry registry)throws IOException{
        MessageDigest md=sha();
        try(var out=new DataOutputStream(new DigestOutputStream(OutputStream.nullOutputStream(),md))){
            out.writeUTF("TLC_FUNDING_REGISTRY_COMMITMENT_1");
            uuid(out,registry.worldId());out.writeLong(registry.revision());out.writeInt(registry.works().size());
            for(var e:new TreeMap<>(registry.works()).entrySet()){
                uuid(out,e.getKey());var v=e.getValue();out.writeUTF(v.dimension());
                var ledger=v.ledger();var plan=ledger.plan();
                uuid(out,plan.workId());out.writeUTF(plan.exactDigest());out.writeInt(plan.bill().size());
                for(var material:new TreeMap<>(plan.bill()).entrySet()){
                    out.writeUTF(material.getKey());out.writeInt(material.getValue());
                }
                out.writeUTF(ledger.phase().name());
                out.writeInt(ledger.deposits().size());
                for(var d:new TreeMap<>(ledger.deposits()).entrySet()){
                    uuid(out,d.getKey());depositReceipt(out,d.getValue());
                }
                out.writeInt(ledger.returns().size());
                for(var r:new TreeMap<>(ledger.returns()).entrySet()){
                    uuid(out,r.getKey());returnReceipt(out,r.getValue());
                }
            }
        }
        return HexFormat.of().formatHex(md.digest());
    }

    private static boolean same(Intent a,Intent b){
        return a.direction()==b.direction()&&a.receiptId().equals(b.receiptId())
            &&a.before().equals(b.before())&&a.after().equals(b.after())
            &&a.base().equals(b.base())&&a.candidate().equals(b.candidate());
    }
    private static Plan plan(WorldFundingRegistry base,UUID work){
        var entry=base.works().get(work);need(entry!=null);return entry.ledger().plan();
    }
    /**
     * Produce private canonical bytes of the exact intent. For a return, the
     * independently attested original deposit Intent remains mandatory.
     * Rebuild through the existing factories before encoding; no trust in
     * independently constructed candidates or changed original witness.
     */
    public static byte[] encode(Intent intent,Intent originalDeposit){
        try{return encodeExact(Objects.requireNonNull(intent),originalDeposit);}
        catch(IOException|RuntimeException invalid){throw refused();}
    }
    private static byte[] encodeExact(Intent intent,Intent originalDeposit)throws IOException{
        var binding=intent.candidate().receiptOwner(intent.receiptId()).orElseThrow(FundingTransferIntentCodec::refused);
        var selected=plan(intent.base(),binding.workId());
        var candidateEntry=intent.candidate().works().get(binding.workId());
        need(candidateEntry!=null&&binding.dimension().equals(intent.before().dimension()));
        Deposit d=null;ReturnReceipt r=null;String originalPin=null;
        if(intent.direction()==Direction.DEPOSIT){
            need(originalDeposit==null&&binding.kind()==WorldFundingRegistry.ReceiptKind.DEPOSIT);
            d=candidateEntry.ledger().deposits().get(intent.receiptId());
            need(d!=null&&same(intent,deposit(intent.base(),intent.before(),selected,d)));
        }else{
            need(intent.direction()==Direction.RETURN&&originalDeposit!=null
                &&originalDeposit.direction()==Direction.DEPOSIT
                &&binding.kind()==WorldFundingRegistry.ReceiptKind.RETURN);
            r=candidateEntry.ledger().returns().get(intent.receiptId());
            need(r!=null&&same(intent,refund(intent.base(),intent.before(),selected,r,originalDeposit)));
            originalPin=commitment(encodeExact(originalDeposit,null));
        }
        ByteArrayOutputStream bytes=new ByteArrayOutputStream(1024);
        try(var out=new DataOutputStream(bytes)){
            out.writeInt(MAGIC);out.writeInt(VERSION);out.writeByte(d!=null?1:2);
            out.writeUTF(registryCommitment(intent.base()));
            out.writeUTF(registryCommitment(intent.candidate()));
            physical(out,intent.before());physical(out,intent.after());
            if(d!=null)depositReceipt(out,d);
            else{ returnReceipt(out,r);out.writeUTF(originalPin); }
        }
        byte[] raw=bytes.toByteArray();need(raw.length<=MAX_BYTES);return raw;
    }

    /** Caller retains this commitment independently in the authoritative
     * one-shot intent journal before mutation. A matching digest is integrity
     * only, NOT authorization, proven transfer, provenance or durability. */
    public static String commitment(byte[] raw){
        need(raw!=null&&raw.length>0&&raw.length<=MAX_BYTES);
        return HexFormat.of().formatHex(sha().digest(raw.clone()));
    }

    /**
     * Open only an exact independently committed candidate, bound to the
     * independently supplied full base registry and original deposit witness.
     * Decoding derives a hypothetical candidate by existing validated factories
     * and accepts only a byte-identical canonical re-encoding. An older valid
     * base/commitment is not rejected by magic: the owner must establish the
     * current world/lineage, unspent intent and freshness outside this codec.
     */
    public static Intent restore(byte[] raw,String expectedCommitment,WorldFundingRegistry exactBase,
            Intent originalDeposit){
        need(raw!=null&&raw.length>0&&raw.length<=MAX_BYTES&&pin(expectedCommitment)&&exactBase!=null);
        byte[] snapshot=raw.clone();
        need(MessageDigest.isEqual(sha().digest(snapshot),HexFormat.of().parseHex(expectedCommitment)));
        try(var in=new DataInputStream(new ByteArrayInputStream(snapshot))){
            need(in.readInt()==MAGIC&&in.readInt()==VERSION);
            int kind=in.readUnsignedByte();need(kind==1||kind==2);
            String basePin=ascii(in,64),candidatePin=ascii(in,64);
            need(pin(basePin)&&pin(candidatePin)&&registryCommitment(exactBase).equals(basePin));
            Physical before=physical(in),after=physical(in);
            final Intent candidate;
            if(kind==1){
                need(originalDeposit==null);
                var d=depositReceipt(in);
                candidate=deposit(exactBase,before,plan(exactBase,d.workId()),d);
            }else{
                need(originalDeposit!=null&&originalDeposit.direction()==Direction.DEPOSIT);
                var r=returnReceipt(in);String originalPin=ascii(in,64);
                need(pin(originalPin)&&commitment(encodeExact(originalDeposit,null)).equals(originalPin));
                candidate=refund(exactBase,before,plan(exactBase,r.workId()),r,originalDeposit);
            }
            need(in.read()==-1&&candidate.after().equals(after)
                &&registryCommitment(candidate.candidate()).equals(candidatePin)
                &&Arrays.equals(snapshot,encodeExact(candidate,originalDeposit)));
            return candidate;
        }catch(IOException|RuntimeException invalid){throw refused();}
    }
}
