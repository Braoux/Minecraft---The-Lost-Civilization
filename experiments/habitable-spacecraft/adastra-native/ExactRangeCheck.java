import net.neoforged.neoforgespi.language.MavenVersionAdapter;
import org.apache.maven.artifact.versioning.DefaultArtifactVersion;
import org.apache.maven.artifact.versioning.InvalidVersionSpecificationException;

/** Actual installed FML/Maven metadata parser, no world/mod loading. */
public final class ExactRangeCheck {
    private static void must(boolean c){if(!c)throw new IllegalStateException("range guard");}
    public static void main(String[] args){
        must(args.length==1 && "[1.16.26]".equals(args[0]));
        boolean refused=false;
        try{MavenVersionAdapter.createFromVersionSpec("[1.16.26,1.16.26]");}
        catch(RuntimeException e){refused=e.getCause() instanceof InvalidVersionSpecificationException;}
        must(refused);
        var r=MavenVersionAdapter.createFromVersionSpec(args[0]);
        must(r.containsVersion(new DefaultArtifactVersion("1.16.26"))&&!r.containsVersion(new DefaultArtifactVersion("1.16.25"))&&!r.containsVersion(new DefaultArtifactVersion("1.16.27")));
        System.out.println("TLC_ADASTRA_HABITAT_RANGE_PASS duplicate_endpoint_refused=1 singleton_exact=1 minecraft=0");
    }
}
