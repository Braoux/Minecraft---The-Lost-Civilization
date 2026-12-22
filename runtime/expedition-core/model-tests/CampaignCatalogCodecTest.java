package fr.tlc.expedition.core;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import static fr.tlc.expedition.core.CampaignFacts.*;

public final class CampaignCatalogCodecTest {
    private static final String PIN="08ef5d83b583338b437f399cae094292e50e186d7931b41cd5c32a7b8296dc82";
    private static final Set<String> EFFECTS=Set.of("effect-spare","effect-sort","effect-stamp");
    private static int checks;
    private static void is(Object actual,Object expected){
        if(!java.util.Objects.equals(actual,expected))throw new AssertionError("case "+checks);
        checks++;
    }

    private static Catalog load(byte[] bytes,String digest,Set<String> effects)throws IOException{
        return CampaignCatalogCodec.load(new ByteArrayInputStream(bytes),digest,effects);
    }

    private static void reject(byte[] bytes,String digest,Set<String> effects)throws Exception{
        try{load(bytes,digest,effects);}
        catch(IOException refused){is(refused.getMessage(),"invalid campaign catalog");return;}
        throw new AssertionError("accepted malformed or unauthorized catalog");
    }

    private static String digest(byte[] raw)throws Exception{
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));
    }

    public static void main(String[] args)throws Exception{
        if(args.length!=2)throw new IllegalArgumentException("expected golden hex and compiled Python artifact");
        byte[] golden=HexFormat.of().parseHex(Files.readString(Path.of(args[0])).strip());
        byte[] python=Files.readAllBytes(Path.of(args[1]));
        is(Arrays.equals(golden,python),true);
        is(digest(golden),PIN);
        var stamp=new Rule("event-stamp","effect-stamp",1,
            List.of(List.of("fact-common","fact-b"),List.of("fact-a","fact-common")),Set.of("fact-stamped"));
        var sort=new Rule("event-sort","effect-sort",2,List.of(List.of("fact-stamped")),Set.of("fact-sorted"));
        var built=new Catalog(7,Set.of("fact-b","fact-common","fact-a"),EFFECTS,
            Map.of(stamp.event(),stamp,sort.event(),sort));
        is(Arrays.equals(built.canonicalBytes(),golden),true);
        is(built.identity(),PIN);
        var compiled=load(python,PIN,EFFECTS);
        is(compiled,built);
        is(Arrays.equals(compiled.canonicalBytes(),python),true);
        is(load(built.canonicalBytes(),PIN,EFFECTS),compiled);
        // Existing snapshot codec binds the same identity; the compiler grants nothing by loading.
        var scope=new UUID(0,7);
        var ledger=new CampaignFacts(scope,compiled);
        is(ledger.positiveFacts(),Set.of());
        is(ledger.eligible(),List.of());
        var checkpoint=CampaignSnapshotCodec.encode(built,scope,ledger.snapshot());
        is(CampaignSnapshotCodec.decode(compiled,scope,checkpoint),ledger.snapshot());
        reject(python,"0".repeat(64),EFFECTS);
        reject(python,PIN.toUpperCase(java.util.Locale.ROOT),EFFECTS);
        reject(python,null,EFFECTS);
        reject(python,PIN,Set.of("effect-sort","effect-stamp"));
        reject(python,PIN,Set.of("effect-sort","effect-spare"));
        reject(Arrays.copyOf(python,python.length-1),PIN,EFFECTS);
        reject(new byte[CampaignCatalogCodec.MAX_BYTES+1],PIN,EFFECTS);
        byte[] trailing=Arrays.copyOf(python,python.length+1);
        reject(trailing,digest(trailing),EFFECTS);
        int start=2+"TLC-CAMPAIGN-CATALOG-1".length()+4+4;
        int n=2+"fact-a".length();
        byte[] order=python.clone();
        System.arraycopy(python,start+n,order,start,n);
        System.arraycopy(python,start,order,start+n,n);
        reject(order,digest(order),EFFECTS); // semantically equivalent, noncanonical bytes
        byte[] duplicate=python.clone();
        System.arraycopy(python,start,duplicate,start+n,n);
        reject(duplicate,digest(duplicate),EFFECTS);
        byte[] excessive=python.clone();
        excessive[start-1]=65;
        reject(excessive,digest(excessive),EFFECTS);
        byte[] ascii=python.clone();
        ascii[start+2]=(byte)0xff;
        reject(ascii,digest(ascii),EFFECTS);
        System.out.println("CampaignCatalogCodecTest PASS "+checks+" checks");
    }
}
