package fr.tlc.expedition.core;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.UUID;
import static fr.tlc.expedition.core.CampaignFacts.*;

/** Canonical checkpoint wire format, server internal. Checksum detects damage, not hostile authorship. */
public final class CampaignSnapshotCodec {
    public static final int MAX_BYTES=65_536;
    private static final long MAGIC=0x544c434641435453L; // TLCFACTS
    private static final int HASH_BYTES=32, HEADER=8+2+4+HASH_BYTES+16+2;
    private CampaignSnapshotCodec(){}

    public static byte[] encode(Catalog catalog,UUID scope,Snapshot snapshot)throws IOException{
        validate(catalog,scope,snapshot);
        var bytes=new ByteArrayOutputStream();
        try(var out=new DataOutputStream(bytes)){
            out.writeLong(MAGIC);out.writeShort(snapshot.schema());out.writeInt(snapshot.catalogRevision());
            out.write(HexFormat.of().parseHex(snapshot.catalogIdentity()));uuid(out,snapshot.scope());
            out.writeShort(snapshot.ledger().size());
            for(var entry:snapshot.ledger()){
                switch(entry){
                    case Witnessed w -> {out.writeByte(1);id(out,w.fact());uuid(out,w.witness());}
                    case Requested r -> {out.writeByte(2);request(out,r);}
                    case Settled s -> {
                        out.writeByte(3);request(out,s.proposal().request());id(out,s.proposal().effect());
                        out.writeByte(switch(s.outcome()){
                            case VERIFIED_EFFECT -> 1;
                            case VERIFIED_NO_EFFECT -> 2;
                            case UNKNOWN -> throw invalid();
                        });
                        uuid(out,s.evidence());
                    }
                    case Rearmed r -> {out.writeByte(4);request(out,r.completed());}
                }
            }
        }
        byte[] body=bytes.toByteArray();
        if(body.length+HASH_BYTES>MAX_BYTES)throw invalid();
        bytes.write(sum(body));
        return bytes.toByteArray();
    }

    public static Snapshot decode(Catalog catalog,UUID scope,byte[] serialized)throws IOException{
        if(serialized==null||serialized.length<HEADER+HASH_BYTES||serialized.length>MAX_BYTES)throw invalid();
        byte[] copy=serialized.clone();
        int end=copy.length-HASH_BYTES;
        byte[] body=Arrays.copyOf(copy,end);
        if(!MessageDigest.isEqual(sum(body),Arrays.copyOfRange(copy,end,copy.length)))throw invalid();
        try(var in=new DataInputStream(new ByteArrayInputStream(body))){
            if(in.readLong()!=MAGIC||in.readUnsignedShort()!=SCHEMA)throw invalid();
            int revision=in.readInt();
            String identity=HexFormat.of().formatHex(exact(in,HASH_BYTES));
            UUID actualScope=uuid(in);
            if(catalog==null||scope==null||!scope.equals(actualScope)||revision!=catalog.revision()
                ||!identity.equals(catalog.identity()))throw invalid();
            int count=in.readUnsignedShort();
            if(count>MAX_LEDGER)throw invalid();
            var entries=new ArrayList<Entry>(count);
            for (int i=0;i<count;i++){
                entries.add(switch(in.readUnsignedByte()){
                    case 1 -> new Witnessed(scope,id(in),uuid(in));
                    case 2 -> request(in,scope);
                    case 3 -> {
                        var proposal=new Proposal(scope,request(in,scope),id(in));
                        var outcome=switch(in.readUnsignedByte()){
                            case 1 -> EffectWitness.VERIFIED_EFFECT;
                            case 2 -> EffectWitness.VERIFIED_NO_EFFECT;
                            default -> throw invalid();
                        };
                        yield new Settled(proposal,outcome,uuid(in));
                    }
                    case 4 -> new Rearmed(request(in,scope));
                    default -> throw invalid();
                });
            }
            if(in.read()!=-1)throw invalid();
            var snapshot=new Snapshot(SCHEMA,revision,identity,scope,entries);
            validate(catalog,scope,snapshot);
            return snapshot;
        }catch(IOException|IllegalArgumentException|NullPointerException refused){throw invalid();}
    }

    private static void validate(Catalog catalog,UUID scope,Snapshot snapshot)throws IOException{
        try{CampaignFacts.restore(catalog,scope,snapshot);}
        catch(IllegalArgumentException|NullPointerException refused){throw invalid();}
    }
    private static byte[] exact(DataInputStream in,int n)throws IOException{
        var data=in.readNBytes(n);
        if(data.length!=n)throw invalid();
        return data;
    }
    private static void id(DataOutputStream out,String id)throws IOException{
        byte[] text=id.getBytes(StandardCharsets.US_ASCII);
        if(text.length<1||text.length>38)throw invalid();
        out.writeByte(text.length);out.write(text);
    }
    private static String id(DataInputStream in)throws IOException{
        int n=in.readUnsignedByte();
        if(n<1||n>38)throw invalid();
        byte[] data=exact(in,n);
        for(byte b:data)if(!(b>='a'&&b<='z')&&!(b>='0'&&b<='9')&&b!='-')throw invalid();
        return new String(data,StandardCharsets.US_ASCII);
    }
    private static void uuid(DataOutputStream out,UUID v)throws IOException{
        out.writeLong(v.getMostSignificantBits());out.writeLong(v.getLeastSignificantBits());
    }
    private static UUID uuid(DataInputStream in)throws IOException{return new UUID(in.readLong(),in.readLong());}
    private static void request(DataOutputStream out,Requested request)throws IOException{
        uuid(out,request.request());id(out,request.event());out.writeByte(request.occurrence());
    }
    private static Requested request(DataInputStream in,UUID scope)throws IOException{
        return new Requested(scope,uuid(in),id(in),in.readUnsignedByte());
    }
    public static String digest(byte[] raw){return HexFormat.of().formatHex(sum(raw));}
    private static byte[] sum(byte[] bytes){
        try{return MessageDigest.getInstance("SHA-256").digest(bytes);}
        catch(NoSuchAlgorithmException unavailable){throw new IllegalStateException(unavailable);}
    }
    private static IOException invalid(){return new IOException("invalid campaign checkpoint");}
}
