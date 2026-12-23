#!/usr/bin/env python3
"""Static provenance of NeoForge dedicated game directory. No launcher/mod loading."""
import hashlib
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile

ARTIFACTS = {
    "fml": ("libraries/net/neoforged/fancymodloader/loader/4.0.45/loader-4.0.45.jar",
            "8390398e67df23e72d85ed809685be2752c8ec545b7cbb6ad4b70fdc81e4dcd4"),
    "modlauncher": ("libraries/cpw/mods/modlauncher/11.0.5/modlauncher-11.0.5.jar",
                    "fd9b9fc7cf043d2264ea0113eac6b258f0a71fece5b00e831bfbdf9726c78a24"),
}
ARGS = "libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
CAP = 512 << 10
STAGE = "input"

def need(ok):
    if not ok:
        raise ValueError("unverified provenance")

def exact(root, filename, maximum):
    p=root/filename
    need(p.resolve() == p and p.is_relative_to(root) and p.is_file() and not p.is_symlink())
    need(0 < p.stat().st_size <= maximum and p.stat().st_nlink == 1)
    return p

def contains_in_order(text,tokens):
    cursor=0
    for token in tokens:
        at=text.find(token,cursor)
        if at<0:return False
        cursor=at+len(token)
    return True

def method(text, declaration):
    # javap separates each member with a blank line.
    matches=[part for part in text.split("\n\n") if declaration in part.splitlines()[:1]]
    need(len(matches)==1)
    return matches[0]

def dis(java,jar,class_name,cwd):
    def cap_file():
        resource.setrlimit(resource.RLIMIT_FSIZE,(CAP,CAP))
    with tempfile.TemporaryFile(dir=cwd) as sink:
        child=subprocess.run([str(java),"-m","jdk.jdeps/com.sun.tools.javap.Main",
            "-p","-c","-classpath",str(jar),class_name],cwd=cwd,stdin=subprocess.DEVNULL,
            stdout=sink,stderr=subprocess.STDOUT,timeout=25,check=False,
            env={"HOME":str(cwd),"LANG":"C.UTF-8","PATH":"/usr/bin:/bin"},preexec_fn=cap_file)
        sink.seek(0)
        data=sink.read(CAP+1)
    need(child.returncode==0 and len(data)<=CAP)
    return data.decode("utf-8","strict")

def analyze(fml,ml,service):
    setup=method(fml,"  public static void setup(cpw.mods.modlauncher.api.IEnvironment);")
    resolve=method(fml,"  public static void loadAbsolutePaths(java.nio.file.Path);")
    need(contains_in_order(setup,("IEnvironment$Keys.GAMEDIR","IEnvironment.getProperty",
                                 "Optional.orElseThrow","Method loadAbsolutePaths")))
    need(contains_in_order(resolve,("Field relativePath","Path.resolve:","Path.toAbsolutePath:",
                                   "Path.normalize:","Field absolutePath")))
    # Restrict to jopt processArguments, not a similarly named option from another method.
    declarations=[x for x in ml.splitlines() if x.startswith("  ") and " void processArguments(" in x]
    need(len(declarations)==1)
    proc=method(ml,declarations[0])
    need(contains_in_order(proc,("// String gameDir","// String .\n","Path.of:",
                                "ArgumentAcceptingOptionSpec.defaultsTo","Field gameDirOption",
                                "IEnvironment$Keys.GAMEDIR","Environment.computePropertyIfAbsent")))
    resolve_arg=method(ml,"  private java.nio.file.Path lambda$processArguments$1(cpw.mods.modlauncher.api.TypesafeMap$Key);")
    need(contains_in_order(resolve_arg,("Field gameDirOption","OptionSet.valueOf","java/nio/file/Path")))
    need("FMLPaths.setup:" in service)
    print("TLC_264_FML_STATIC argument_default=dot environment_key=GAMEDIR normalized_absolute=1 service_setup=1")

def main(argv):
    global STAGE
    need(len(argv)==3)
    root=Path(argv[1]);java=Path(argv[2])
    need(root.is_absolute() and root.resolve()==root and root.is_dir())
    need(java.is_absolute() and java.resolve()==java and java.is_file() and java.name=="java")
    STAGE="artifact_pins"; jars={}
    for name,(path,digest) in ARTIFACTS.items():
        jar=exact(root,path,4<<20)
        need(hashlib.sha256(jar.read_bytes()).hexdigest()==digest)
        jars[name]=jar
        print(f"TLC_264_FML_PIN role={name} sha256={digest}")
    STAGE="argfile"
    args=exact(root,ARGS,1<<20).read_text(encoding="utf-8")
    need(not re.search(r'(?i)gameDir|user[.]dir|JDK_JAVA_OPTIONS|JAVA_TOOL_OPTIONS',args))
    module=[line[3:].split(':') for line in args.splitlines() if line.startswith('-p ')]
    need(len(module)==1)
    legacy=[line.split('=',1)[1].split(':') for line in args.splitlines() if line.startswith('-DlegacyClassPath=')]
    need(len(legacy)==1)
    family='libraries/cpw/mods/modlauncher/'
    need(not any(path.startswith(family) for path in module[0]))
    actual=[path for path in legacy[0] if path.startswith(family)]
    need(actual==[ARTIFACTS['modlauncher'][0]])
    print("TLC_264_FML_ARGFILE no_path_override=1 modlauncher_legacy=11.0.5")
    STAGE="javap"
    fml=dis(java,jars["fml"],"net.neoforged.fml.loading.FMLPaths",root)
    ml=dis(java,jars["modlauncher"],"cpw.mods.modlauncher.ArgumentHandler",root)
    service=dis(java,jars["fml"],"net.neoforged.fml.loading.FMLServiceProvider",root)
    STAGE="bytecode_pattern"
    analyze(fml,ml,service)
    print("TLC_264_FML_STATIC_COMPLETE minecraft=0 mods_executed=0")

if __name__=="__main__":
    try:main(sys.argv)
    except Exception:
        print(f"TLC_264_FML_STATIC_REFUSED stage={STAGE}",file=sys.stderr)
        raise SystemExit(2)
