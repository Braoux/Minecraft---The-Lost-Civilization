package fr.tlc.expedition.core;

import java.io.ByteArrayInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import static fr.tlc.expedition.core.CampaignFacts.*;

/** Inert author data only. Digest pin and native effect registry must come from the trusted host. */
public final class CampaignCatalogCodec {
    public static final int MAX_BYTES=131_072;
    private static final String MAGIC="TLC-CAMPAIGN-CATALOG-1";
    private CampaignCatalogCodec(){}

    /** Reads one bounded private artifact; the caller owns the stream and chooses the expected digest. */
    public static Catalog load(InputStream input,String expectedIdentity,Set<String> allowedNativeEffects)
            throws IOException {
        if(input==null||expectedIdentity==null||!expectedIdentity.matches("[0-9a-f]{64}")
            ||allowedNativeEffects==null)throw invalid();
        // Keep underlying paths/stream errors out of externally projected diagnostics.
        final byte[] raw;
        try{raw=input.readNBytes(MAX_BYTES+1);}
        catch(IOException unreadable){throw invalid();}
        if(raw.length==0||raw.length>MAX_BYTES)throw invalid();
        try(var in=new DataInputStream(new ByteArrayInputStream(raw))){
            if(!MAGIC.equals(token(in)))throw invalid();
            int revision=in.readInt();
            var witnessed=unique(in,0,MAX_NODES);
            var effects=unique(in,0,MAX_NODES);
            if(!allowedNativeEffects.containsAll(effects))throw invalid();
            int count=count(in,1,MAX_NODES);
            Map<String,Rule> rules=new TreeMap<>();
            for(int i=0;i<count;i++){
                String event=token(in),effect=token(in);
                int occurrences=count(in,1,MAX_OCCURRENCES);
                int routes=count(in,1,8);
                var anyOf=new ArrayList<List<String>>(routes);
                for(int r=0;r<routes;r++)anyOf.add(tokens(in,0,8));
                var grants=unique(in,1,8);
                if(rules.putIfAbsent(event,new Rule(event,effect,occurrences,anyOf,grants))!=null)
                    throw invalid();
            }
            if(in.read()!=-1)throw invalid();
            var catalog=new Catalog(revision,witnessed,effects,rules);
            // Reject reorderings, normalization aliases or alternate framing even at the same identity.
            if(!Arrays.equals(raw,catalog.canonicalBytes())||!expectedIdentity.equals(catalog.identity()))
                throw invalid();
            return catalog;
        }catch(IOException|IllegalArgumentException|NullPointerException refused){throw invalid();}
    }

    private static int count(DataInputStream in,int min,int max)throws IOException {
        int n=in.readInt();
        if(n<min||n>max)throw invalid();
        return n;
    }

    private static List<String> tokens(DataInputStream in,int min,int max)throws IOException {
        int n=count(in,min,max);
        var xs=new ArrayList<String>(n);
        for(int i=0;i<n;i++)xs.add(token(in));
        return xs;
    }

    private static Set<String> unique(DataInputStream in,int min,int max)throws IOException {
        var xs=tokens(in,min,max);
        var selected=new HashSet<>(xs);
        if(selected.size()!=xs.size())throw invalid();
        return selected;
    }

    private static String token(DataInputStream in)throws IOException {
        int n=in.readUnsignedShort();
        if(n<1||n>38)throw invalid();
        byte[] raw=in.readNBytes(n);
        if(raw.length!=n)throw invalid();
        for(byte b:raw)if(b<0x21||b>0x7e)throw invalid();
        return new String(raw,StandardCharsets.US_ASCII);
    }

    private static IOException invalid(){return new IOException("invalid campaign catalog");}
}
