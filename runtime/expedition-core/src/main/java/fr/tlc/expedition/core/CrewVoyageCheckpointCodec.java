package fr.tlc.expedition.core;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.UUID;
import static fr.tlc.expedition.core.CrewVoyageRoles.*;

/** Versioned, fixed-width private checkpoint wire format. A checksum detects
 * damage, not authorship; trustworthy world identity and save authority are
 * caller obligations. No persistence side effects or live actor authority.
 */
public final class CrewVoyageCheckpointCodec {
    private static final long MAGIC=0x544c434352455731L; // TLCCREW1
    private static final long TERMINAL_MAGIC=0x544c434352454e44L; // TLCCREND, disjoint format
    private static final int SCHEMA=1, COMPLETION_SCHEMA=1, HASH=32, HEADER=8+2+16*3+2, ENTRY=16*2+1;
    public static final int MAX_BYTES=HEADER+MAX_OBSERVATIONS*ENTRY+HASH;
    private static final int TERMINAL_EVENTS=4*16;
    public static final int MAX_TERMINAL_BYTES=MAX_BYTES+TERMINAL_EVENTS;
    private CrewVoyageCheckpointCodec(){}

    /** The world, episode/session and physical vehicle are independently expected by the native host. */
    public record Scope(UUID world,UUID session,UUID vehicle) {
        public Scope {
            if(world==null||session==null||vehicle==null)throw new IllegalArgumentException("invalid crew scope");
        }
    }

    public static byte[] encode(Scope scope,Checkpoint checkpoint)throws IOException{
        if(scope==null||checkpoint==null||!scope.session().equals(checkpoint.session())
            ||!scope.vehicle().equals(checkpoint.vehicle()))throw invalid();
        var bytes=new ByteArrayOutputStream();
        try(var out=new DataOutputStream(bytes)){
            out.writeLong(MAGIC);out.writeShort(SCHEMA);
            uuid(out,scope.world());uuid(out,scope.session());uuid(out,scope.vehicle());
            out.writeShort(checkpoint.ledger().size());
            for(var e:checkpoint.ledger()){
                uuid(out,e.event());uuid(out,e.actor());
                out.writeByte(switch(e.role()){
                    case DRIVER -> 1;case ENGINEER -> 2;case NAVIGATION -> 3;case OPERATIONS -> 4;
                });
            }
        }
        byte[] body=bytes.toByteArray();
        if(body.length+HASH>MAX_BYTES)throw invalid();
        bytes.write(sum(body));
        return bytes.toByteArray();
    }

    public static Checkpoint decode(Scope expected,byte[] serialized)throws IOException{
        if(expected==null||serialized==null||serialized.length<HEADER+HASH||serialized.length>MAX_BYTES)throw invalid();
        byte[] data=serialized.clone();int end=data.length-HASH;
        byte[] body=Arrays.copyOf(data,end);
        if(!MessageDigest.isEqual(sum(body),Arrays.copyOfRange(data,end,data.length)))throw invalid();
        try(var in=new DataInputStream(new ByteArrayInputStream(body))){
            if(in.readLong()!=MAGIC||in.readUnsignedShort()!=SCHEMA
                ||!uuid(in).equals(expected.world())||!uuid(in).equals(expected.session())||!uuid(in).equals(expected.vehicle()))throw invalid();
            int count=in.readUnsignedShort();
            if(count>MAX_OBSERVATIONS||body.length!=HEADER+count*ENTRY)throw invalid();
            var ledger=new ArrayList<Contribution>(count);
            for(int i=0;i<count;i++){
                UUID event=uuid(in),actor=uuid(in);
                Role role=switch(in.readUnsignedByte()){
                    case 1 -> Role.DRIVER;case 2 -> Role.ENGINEER;case 3 -> Role.NAVIGATION;case 4 -> Role.OPERATIONS;
                    default -> throw invalid();
                };
                ledger.add(new Contribution(event,actor,role));
            }
            if(in.read()!=-1)throw invalid();
            return new Checkpoint(expected.session(),expected.vehicle(),ledger);
        }catch(IOException|IllegalArgumentException|NullPointerException refused){throw invalid();}
    }

    /** Distinct terminal envelope. The active v1 encoding is unchanged and
     * never accepted here. No durable write or new authority is supplied. */
    public static byte[] encodeCompletion(Scope scope,Completion completion)throws IOException{
        if(scope==null||completion==null||!scope.session().equals(completion.session())
            ||!scope.vehicle().equals(completion.vehicle()))throw invalid();
        var bytes=new ByteArrayOutputStream();
        try(var out=new DataOutputStream(bytes)){
            out.writeLong(TERMINAL_MAGIC);out.writeShort(COMPLETION_SCHEMA);
            uuid(out,scope.world());uuid(out,scope.session());uuid(out,scope.vehicle());
            out.writeShort(completion.ledger().size());
            for(var e:completion.ledger()){
                uuid(out,e.event());uuid(out,e.actor());
                out.writeByte(switch(e.role()){
                    case DRIVER -> 1;case ENGINEER -> 2;case NAVIGATION -> 3;case OPERATIONS -> 4;
                });
            }
            // Fixed schema order, independent of Map or enum iteration order.
            for(Role role:new Role[]{Role.DRIVER,Role.ENGINEER,Role.NAVIGATION,Role.OPERATIONS})
                uuid(out,completion.matchingEvents().get(role));
        }
        byte[] body=bytes.toByteArray();
        if(body.length+HASH>MAX_TERMINAL_BYTES)throw invalid();
        bytes.write(sum(body));return bytes.toByteArray();
    }
    /** A terminal record is not a Checkpoint and has no recover path. An
     * independently selected terminal digest/world-save receipt is still
     * required. Hash and stored matching do not authenticate native events. */
    public static Completion decodeCompletion(Scope expected,byte[] serialized)throws IOException{
        if(expected==null||serialized==null||serialized.length<HEADER+TERMINAL_EVENTS+HASH
            ||serialized.length>MAX_TERMINAL_BYTES)throw invalid();
        byte[] data=serialized.clone();int end=data.length-HASH;
        byte[] body=Arrays.copyOf(data,end);
        if(!MessageDigest.isEqual(sum(body),Arrays.copyOfRange(data,end,data.length)))throw invalid();
        try(var in=new DataInputStream(new ByteArrayInputStream(body))){
            if(in.readLong()!=TERMINAL_MAGIC||in.readUnsignedShort()!=COMPLETION_SCHEMA
                ||!uuid(in).equals(expected.world())||!uuid(in).equals(expected.session())||!uuid(in).equals(expected.vehicle()))throw invalid();
            int count=in.readUnsignedShort();
            if(count<4||count>MAX_OBSERVATIONS||body.length!=HEADER+count*ENTRY+TERMINAL_EVENTS)throw invalid();
            var ledger=new ArrayList<Contribution>(count);
            for(int i=0;i<count;i++){
                UUID event=uuid(in),actor=uuid(in);
                Role role=switch(in.readUnsignedByte()){
                    case 1 -> Role.DRIVER;case 2 -> Role.ENGINEER;case 3 -> Role.NAVIGATION;case 4 -> Role.OPERATIONS;
                    default -> throw invalid();
                };
                ledger.add(new Contribution(event,actor,role));
            }
            var selected=new EnumMap<Role,UUID>(Role.class);
            for(Role role:new Role[]{Role.DRIVER,Role.ENGINEER,Role.NAVIGATION,Role.OPERATIONS})selected.put(role,uuid(in));
            if(in.read()!=-1)throw invalid();
            return new Completion(expected.session(),expected.vehicle(),ledger,selected);
        }catch(IOException|IllegalArgumentException|NullPointerException refused){throw invalid();}
    }

    private static void uuid(DataOutputStream out,UUID v)throws IOException{
        out.writeLong(v.getMostSignificantBits());out.writeLong(v.getLeastSignificantBits());
    }
    private static UUID uuid(DataInputStream in)throws IOException{return new UUID(in.readLong(),in.readLong());}
    private static byte[] sum(byte[] bytes){
        try{return MessageDigest.getInstance("SHA-256").digest(bytes);}
        catch(NoSuchAlgorithmException unavailable){throw new IllegalStateException(unavailable);}
    }
    private static IOException invalid(){return new IOException("invalid crew checkpoint");}
}
