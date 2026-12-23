#!/usr/bin/env python3
"""Synthetic #264 one-shot runner. Never invoke outside the approved hosted wrapper."""
import hashlib, io, json, os, re, resource, secrets, shutil, signal, stat, tomllib, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

B=Path(__file__).resolve().parent
S=B.parent.parent
J=B/'SpaceRuntimeProof.java'
PINS=[["create-1.21.1-6.0.10.jar","create","6.0.10",19123767,"0e97e49837bed766e6f28a4c95b04885d6acc353","11cc8fc049d2f67f6548c7abfada6b82a3adb5c7ca410a742de04bbca76e03862c518721b88d806f6e6d768a4d68531fdb903a85859b25d1484d550cc7bafd4b","https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar"],["sable-neoforge-1.21.1-2.0.6.jar","sable","2.0.6",12986135,"cf46f7e8c1511f170abcdbee739944f0540549bf","76d293ce751a01cb9c095a3659b0a41e03e005480bc9d76dfdc73ec7c2eabf7923740c7b077921d42616673c496cd5143569f2085ddcebe174fd91d81e2a04b8","https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar"],["create-aeronautics-bundled-1.21.1-1.3.3.jar","aeronautics_bundled","1.3.3",33133981,"fc2757dad6ac888fc7624865d8ad2d2e02fad8f3","e28026fd6447b997f2c9b81c1d939094cf26c5c8572c6194b65282106f17257729efaecec670d0f2c84c6d7b2160102b08abb4e5822cf0fc01a4f4c74e5640a8","https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar"],["create_aeronauten-0.2.0-alpha6c.jar","create_aeronauten","0.2.0-alpha6c",1747448,"8e952a68148ca9cfeb3d8baf0fd8e7742af1dada","49a0828e5c1fb95940f8e2f71ebe8f3927c37dae306388c91d2973c464b973c7b9c7cb8f05a9588f257a31ae41bc0e8a0d2be9a67b3dfd1fc1703c7347a303fa","https://cdn.modrinth.com/data/CUxOFv8t/versions/PJMYWmPj/create_aeronauten-0.2.0-alpha6c.jar"],["dimensional_sable-1.1.0.jar","dimensional_sable","1.1.0",32240,"81024809175b3745d8c0dea5cb95c7b78b0a6a9e","3d9fa7e5eda317bcc42c51235dcdde3b58451bba117d1169cafedf69ee6a65f32f1e0b9ec65f8dbbe4f2a6a7eefb6d803b5098fdc170eb55f6c978a977067657","https://cdn.modrinth.com/data/Iq9c4mLa/versions/qU6WVBqC/dimensional_sable-1.1.0.jar"]]
INSTALLER='https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar'
INSTALLER_HASH='6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff'
WORLD='tlc-space-264-fixture'
ARGS=Path('libraries/net/neoforged/neoforge/21.1.268/unix_args.txt')
NS=r'''set -euo pipefail
echo TLC_264_JAIL_STEP namespace
mount --make-rprivate /
# Parent workspace remains mode 0700; only new jail mountpoint paths need traversal.
umask 022
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
# $1/$2 are a dedicated unused host numeric UID/GID, not runner identity.
uid="$1"; gid="$2"; jail="$3"; java="$4"; source="$5"; nonce="$6"; dims="$7"; immutable="$8"
test "$uid" = 61064; test "$gid" = 61064; test "$(id -u)" = 0
test "$(realpath "$jail")" = "$jail"; test -d "$jail"; test -z "$(ls -A "$jail")"
test "$(realpath "$source")" = "$source"; test "$(realpath "$immutable")" = "$immutable"
test "$(basename "$source")" = "tlc-space-264-fixture-$nonce"
test "$(basename "$immutable")" = "immutable-$nonce"
test -z "$(find "$source" ! -type d ! -type f -print -quit)"
target="/lab/$(basename "$source")"
echo TLC_264_JAIL_STEP mounts
mount -t tmpfs -o size=32m,mode=755,nosuid,nodev,noexec tmpfs "$jail"
mkdir -p "$jail"/{lab,java,etc,dev,proc,tmp,bin,usr/bin}
mkdir "$jail$target"
# Only the disposable fixture is writable; its input mounts are overlaid read-only.
chown -hR "$uid:$gid" "$source"
chmod -R u+rwX,go+rX "$source"
mount --bind "$source" "$jail$target"
mount -o remount,bind,rw,nosuid,nodev,noexec "$jail$target"
# Keep the world writable/noexec; sticky root prevents runtime UID renaming root-owned anchors.
chown 0:"$gid" "$jail$target"
chmod 1775 "$jail$target"
test "$(stat -c "%u:%g:%a" "$jail$target")" = "0:$gid:1775"
anchor="$jail$target/.sable"
native="$anchor/natives"
test ! -e "$anchor" && test ! -L "$anchor"
mkdir -m 0555 "$anchor" "$native"
test "$(realpath -e "$native")" = "$native" && test ! -L "$anchor" && test ! -L "$native"
test "$(stat -c "%u:%a" "$anchor")" = "0:555"
mount -t tmpfs -o size=2m,nr_inodes=4,mode=0700,uid="$uid",gid="$gid",nosuid,nodev,exec tmpfs "$native"
test "$(findmnt -rn -o FSTYPE --target "$native")" = tmpfs
native_id=$(findmnt -rn -o ID --target "$native")
world_id=$(findmnt -rn -o ID --target "$jail$target")
[[ "$native_id" =~ ^[0-9]+$ && "$world_id" =~ ^[0-9]+$ && "$native_id" != "$world_id" ]] || exit 2
native_opts=$(findmnt -rn -o OPTIONS --target "$native")
case ",$native_opts," in *,noexec,*) exit 2;; esac
for opt in rw nosuid nodev; do case ",$native_opts," in *,"$opt",*) ;; *) exit 2;; esac; done
test "$(stat -c "%u:%g:%a" "$native")" = "$uid:$gid:700"
read -r blocks fragment inodes < <(stat -f -c "%b %S %c" "$native")
test "$((blocks*fragment))" -eq 2097152 && test "$inodes" -eq 4
test "$$" -eq 1
test -z "$(ls -A "$native")"
echo TLC_264_RAPIER_TMPFS_READY
# Freeze only the two exact, already indexed immutable trees. Never chmod Java or the parent.
for input in "$immutable/libraries" "$immutable/mods"; do
  test -d "$input"; test "$(realpath "$input")" = "$input"
  test -z "$(find "$input" ! -type d ! -type f -print -quit)"
  test -z "$(find "$input" -type f -links +1 -print -quit)"
  chown -hR 0:0 "$input"
  find "$input" -type d -exec chmod 0555 {} +
  find "$input" -type f -exec chmod 0444 {} +
done
mount --bind "$immutable/libraries" "$jail$target/libraries"
mount -o remount,bind,ro,nosuid,nodev,noexec "$jail$target/libraries"
mount --bind "$immutable/mods" "$jail$target/mods"
mount -o remount,bind,ro,nosuid,nodev,noexec "$jail$target/mods"
test -z "$(find "$java" ! -type d ! -type f ! -type l -print -quit)"
mount --bind "$java" "$jail/java"
mount -o remount,bind,ro,nosuid,nodev "$jail/java"
# No host /etc, /home, /run, /sys, workspace, runner config or log mounts.
printf 'tlcqa:x:%s:%s:TLC synthetic QA:%s/home:/bin/bash\n' "$uid" "$gid" "$target" > "$jail/etc/passwd"
printf 'tlcqa:x:%s:\n' "$gid" > "$jail/etc/group"
printf 'passwd: files\ngroup: files\nhosts: files\n' > "$jail/etc/nsswitch.conf"
printf '127.0.0.1 localhost\n::1 localhost\n' > "$jail/etc/hosts"
# Mount exclusively trusted executable and shared library files, not their directories.
filebind(){
  local path="$1"
  test -f "$path" || return 1
  mkdir -p "$jail$(dirname "$path")" || return 1
  if ! mountpoint -q "$jail$path"; then
    touch "$jail$path" && mount --bind "$path" "$jail$path" \
      && mount -o remount,bind,ro,nosuid,nodev "$jail$path" || return 1
  fi
}
elf_fail(){ printf 'TLC_264_ELF_REFUSED target=%s reason=%s\n' "$1" "$2"; return 1; }
elf_target(){
  local label="$1" path="$2" kind="$3" output libs lib canonical 
  printf 'TLC_264_ELF_TARGET %s\n' "$label"
  test -f "$path" || { elf_fail "$label" TARGET_MISSING; return 1; }
  if test "$kind" = host; then
    filebind "$path" || { elf_fail "$label" TARGET_BIND; return 1; }
    output=$(env -u LD_LIBRARY_PATH ldd "$path") || { elf_fail "$label" LDD_EXIT; return 1; }
  else
    canonical=$(realpath -e "$path") || { elf_fail "$label" TARGET_PATH; return 1; }
    case "$canonical" in "$java"/*) ;; *) elf_fail "$label" TARGET_PATH; return 1;; esac
    # The JVM normally preloads libjvm. ldd on standalone libjava/libnet needs its trusted path.
    # This applies to ldd only; env -i and the final java command remain unchanged.
    output=$(env LD_LIBRARY_PATH="$java/lib/server:$java/lib" ldd "$path") || { elf_fail "$label" LDD_EXIT; return 1; }
  fi
  if grep -Fq 'not found' <<< "$output"; then elf_fail "$label" DEP_MISSING; return 1; fi
  libs=$(awk '/=> \// {print $3} /^[[:space:]]*\/[^ ]+/ {print $1}' <<< "$output" | sort -u) \
    || { elf_fail "$label" DEP_PARSE; return 1; }
  test -n "$libs" || { elf_fail "$label" DEP_PARSE; return 1; }
  while IFS= read -r lib; do
    canonical=$(realpath -e "$lib") || { elf_fail "$label" DEP_PATH; return 1; }
    case "$lib" in
      "$java"/*) case "$canonical" in "$java"/*) ;; *) elf_fail "$label" DEP_PATH; return 1;; esac;;
      /lib/*|/lib64/*|/usr/lib/*|/usr/lib64/*)
        case "$canonical" in /lib/*|/lib64/*|/usr/lib/*|/usr/lib64/*) ;; *) elf_fail "$label" DEP_PATH; return 1;; esac
        filebind "$lib" || { elf_fail "$label" DEP_BIND; return 1; };;
      *) elf_fail "$label" DEP_PATH; return 1;;
    esac
  done <<< "$libs"
}
echo TLC_264_JAIL_STEP elf
elf_target BASH /bin/bash host
elf_target SETPRIV /usr/bin/setpriv host
elf_target JAVABIN "$java/bin/java" jdk
elf_target JVM "$java/lib/server/libjvm.so" jdk
for i in java jli net nio zip verify jimage instrument management; do
  elf_target "LIB${i^^}" "$java/lib/lib$i.so" jdk
done
for device in null zero random urandom; do
  touch "$jail/dev/$device"
  mount --bind "/dev/$device" "$jail/dev/$device"
  mount -o remount,bind,rw,nosuid,noexec "$jail/dev/$device"
done
echo TLC_264_JAIL_STEP proc
mount -t proc -o ro,nosuid,nodev,noexec proc "$jail/proc"
mount -t tmpfs -o size=256m,mode=700,uid=$uid,gid=$gid,nosuid,nodev tmpfs "$jail/tmp"
mount -o remount,ro,nosuid,nodev,noexec "$jail"
# Assert the mandatory isolation mounts were actually established.
for mp in "$jail" "$jail/java" "$jail$target/libraries" "$jail$target/mods"; do
  findmnt -rn -o OPTIONS --target "$mp" | grep -Eq '(^|,)ro(,|$)'
done
findmnt -rn -o OPTIONS --target "$jail$target" | grep -Eq '(^|,)rw(,|$)'
test "$(findmnt -rn -o FSTYPE --target "$jail/proc")" = proc
test ! -e "$jail/run"; test ! -e "$jail/home"; test ! -e "$jail/sys"
echo TLC_264_NAMESPACE_LOOPBACK_ONLY
echo TLC_264_JAIL_TRANSIENT_UID
# No inherited descriptor beyond stdio; never carry host cwd into chroot.
cd /
for fd in /proc/self/fd/*; do
  n="${fd##*/}"
  case "$n" in ''|*[!0-9]*) exit 2;; esac
  if test "$n" -gt 2; then eval "exec $n>&-"; fi
done
echo TLC_264_JAIL_STEP identity
set +e
env -i HOME="$target/home" JAVA_HOME=/java PATH=/java/bin LANG=C.UTF-8 TZ=UTC \
  "$(command -v chroot)" "$jail" /usr/bin/setpriv --reuid "$uid" --regid "$gid" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  /bin/bash --noprofile --norc -c '
    set -euo pipefail
    umask 022
    test "$UID" = 61064
    uidline= gidline= caps= bound= nnp= groups=
    while IFS=: read -r field value; do
      case "$field" in Uid) uidline="$value";; Gid) gidline="$value";; CapEff) caps="$value";; CapBnd) bound="$value";; NoNewPrivs) nnp="$value";; Groups) groups="$value";; esac
    done < /proc/self/status
    read -r real effective saved fs <<< "$uidline"
    test "$real:$effective:$saved:$fs" = 61064:61064:61064:61064
    read -r real effective saved fs <<< "$gidline"
    test "$real:$effective:$saved:$fs" = 61064:61064:61064:61064
    read -r cap <<< "$caps"; read -r bnd <<< "$bound"; read -r no_new_privs <<< "$nnp"
    test "$cap:$bnd:$no_new_privs" = 0000000000000000:0000000000000000:1
    test -z "${groups//[[:space:]]/}"
    test ! -e /run && test ! -e /sys && test ! -e /home || exit 2
    printf "%s\n" TLC_264_UID_DROPPED
    # Reject an actual inherited descriptor >2. The transient glob directory FD
    # is gone before this existence check.
    printf "%s\n" TLC_264_JAIL_STEP_fd
    for fd in /proc/self/fd/*; do
      n="${fd##*/}"
      case "$n" in ""|*[!0-9]*) exit 2;; esac
      if test "$n" -gt 2 && test -L "$fd"; then exit 2; fi
    done
    cd "$1"
    test "$(pwd -P)" = "$1" && test -d .sable/natives && test ! -L .sable && test ! -L .sable/natives || exit 2
    test -w .sable/natives && test ! -w .sable || exit 2
    test -r /java/bin/java && test -x /java/bin/java && test ! -w /java/bin/java || exit 2
    for lib in /java/lib/server/libjvm.so /java/lib/libjava.so /java/lib/libjli.so; do
      test -f "$lib" && test -r "$lib" && test ! -w "$lib" || exit 2
      : < "$lib"
    done
    printf "%s\n" TLC_264_JAIL_STEP_readonly
    shopt -s globstar nullglob dotglob
    for input in libraries mods; do
      test -d "$input" && test -r "$input" && test -x "$input" && test ! -w "$input" || exit 2
      entries=("$input"/**/*); test "${#entries[@]}" -gt 0
      for entry in "${entries[@]}"; do
        test ! -L "$entry" && test ! -w "$entry" || exit 2
        if test -d "$entry"; then
          test -r "$entry" && test -x "$entry" || exit 2
        else
          test -f "$entry" && test -r "$entry" || exit 2
          : < "$entry"
        fi
      done
    done
    printf "%s\n" TLC_264_JAIL_STEP_args_access
    args=libraries/net/neoforged/neoforge/21.1.268/unix_args.txt
    test -f "$args" && test -r "$args" && test ! -L "$args" && test ! -w "$args" || exit 2
    modules= legacy= seen_modules=0 seen_legacy=0
    while IFS= read -r line || test -n "$line"; do
      case "$line" in
        --gameDir*) exit 2;;
        "-p "*) modules="${line#-p }"; seen_modules=$((seen_modules+1));;
        "-DlegacyClassPath="*) legacy="${line#-DlegacyClassPath=}"; seen_legacy=$((seen_legacy+1));;
      esac
    done < "$args"
    test "$seen_modules:$seen_legacy" = 1:1 && test -n "$modules" && test -n "$legacy" || exit 2
    IFS=: read -r -a launch_refs <<< "$modules:$legacy"
    test "${#launch_refs[@]}" -ge 2 && test "${#launch_refs[@]}" -le 1024 || exit 2
    for ref in "${launch_refs[@]}"; do
      [[ "$ref" =~ ^libraries/[A-Za-z0-9_./+-]+\.jar$ ]] || exit 2
      case "/$ref/" in *"/../"*|*"/./"*|*"//"*) exit 2;; esac
      test -f "$ref" && test -r "$ref" && test ! -L "$ref" && test ! -w "$ref" || exit 2
    done
    jars=(mods/*.jar); test "${#jars[@]}" = 6
    printf "%s\n" TLC_264_INPUTS_READONLY
    printf "%s\n" TLC_264_JAIL_STEP_dedicated_exec
    exec /java/bin/java -Xms1G -Xmx3G -Djava.io.tmpdir=/tmp -Djava.awt.headless=true -Dtlc.qa.space264.nonce="$2" \
      -Dtlc.qa.space264.dimensions="$3" -Dtlc.qa.space264.root="$1" \
      @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
  ' jail "$target" "$nonce" "$dims"
child_rc=$?
set -e
# The root supervisor is still PID namespace init. Refuse surviving descendants before opening files.
test "$$" -eq 1
for d in /proc/[0-9]*; do
  test -d "$d" || continue
  test "${d##*/}" = "$$" || { echo TLC_264_RAPIER_POSTCHECK_REFUSED; exit 2; }
done
test "$(realpath -e "$native")" = "$native" && test ! -L "$anchor" && test ! -L "$native"
test "$(stat -c "%u:%a" "$anchor")" = "0:555"
test "$(findmnt -rn -o ID --target "$native")" = "$native_id"
test "$(findmnt -rn -o ID --target "$jail$target")" = "$world_id"
test "$(findmnt -rn -o FSTYPE --target "$native")" = tmpfs
test "$(stat -c "%u:%g:%a" "$jail$target")" = "0:$gid:1775"
test "$(stat -c "%u:%g:%a" "$native")" = "$uid:$gid:700"
native_post_opts=$(findmnt -rn -o OPTIONS --target "$native")
world_post_opts=$(findmnt -rn -o OPTIONS --target "$jail$target")
case ",$native_post_opts," in *,noexec,*) exit 2;; esac
for opt in rw nosuid nodev; do case ",$native_post_opts," in *,"$opt",*) ;; *) exit 2;; esac; done
for opt in rw nosuid nodev noexec; do case ",$world_post_opts," in *,"$opt",*) ;; *) exit 2;; esac; done
read -r blocks fragment inodes < <(stat -f -c "%b %S %c" "$native")
test "$((blocks*fragment))" -eq 2097152 && test "$inodes" -eq 4
shopt -s dotglob nullglob
native_files=("$native"/*)
expected="$native/sable_rapier_x86_64_linux.so"
if test "${#native_files[@]}" -ne 1 || test "${native_files[0]:-}" != "$expected" \
   || test ! -f "$expected" || test -L "$expected" \
   || test "$(stat -c "%s:%h:%u:%g" "$expected")" != "1887608:1:$uid:$gid" \
   || test "$(sha256sum < "$expected" | cut -d " " -f1)" != "442c1ffb2f13250caab0e9e26d8e0aa507bad7d401474a723670f8f76b26832f"; then
  echo TLC_264_RAPIER_POSTCHECK_REFUSED
  exit 2
fi
echo TLC_264_RAPIER_POSTCHECK_PASS
# A successfully stopped child can create POSIX 0600/0700 save entries
# (vanilla saveLevelData uses Files.createTempFile). Runtime UID is distinct
# from the outside verifier. Only after no descendants and all jail/Rapier
# checks pass, hand off read/traverse permission on the exact synthetic
# world output. Never change parent, source root, immutable inputs or JDK.
if test "$child_rc" -ne 0; then exit "$child_rc"; fi
handoff_refuse(){ printf 'TLC_264_WORLD_HANDOFF_REFUSED reason=%s\n' "$1"; exit 2; }
world="$jail$target/tlc-space-264-fixture"
test -d "$world" && test ! -L "$world" && test "$(realpath -e "$world")" = "$world" || handoff_refuse PATH
test "$(findmnt -rn -o ID --target "$world")" = "$world_id" || handoff_refuse MOUNT
# Child had no mount capability; this known writable fixture mount has no
# subscope mounts in the world output. Reject all non-regular entries,
# unexpected owner/group and linked files BEFORE any permission changes.
bad=$(find -P "$world" -xdev ! -type d ! -type f -print -quit) || handoff_refuse TYPE
test -z "$bad" || handoff_refuse TYPE
bad=$(find -P "$world" -xdev \( ! -uid "$uid" -o ! -gid "$gid" \) -print -quit) || handoff_refuse OWNER
test -z "$bad" || handoff_refuse OWNER
bad=$(find -P "$world" -xdev -type f -links +1 -print -quit) || handoff_refuse LINK
test -z "$bad" || handoff_refuse LINK
# Same limits as outer files(root): 4096 descendants, 256MiB aggregate,
# 64MiB per regular file. Report only fixed enum, never untrusted path names.
if ! bounds=$(find -P "$world" -xdev -printf '%y %s %n\n' | awk '
  { n++; if ($1=="f") { if ($3!=1 || $2>67108864) bad=1; total+=$2 }
    else if ($1!="d") bad=1 }
  END { if (bad || n<1 || n-1>4096 || total>268435456) exit 2;
    printf "%d %d",n-1,total }'); then handoff_refuse BOUNDS; fi
# Count restricted entries before handoff; bounded numeric diagnostic only.
restricted=$(find -P "$world" -xdev \( -type f ! -perm -004 -o -type d ! -perm -005 \) -printf '.' | wc -c) || handoff_refuse MODE
[[ "$restricted" =~ ^[0-9]+$ ]] && test "$restricted" -le 4097 || handoff_refuse MODE
# There are no living child processes and the host scratch remains 0700,
# so these exact read/traverse changes expose no output outside the runner.
find -P "$world" -xdev -type d -exec chmod o+rx -- {} + || handoff_refuse MODE
find -P "$world" -xdev -type f -exec chmod o+r -- {} + || handoff_refuse MODE
bad=$(find -P "$world" -xdev \( -type f ! -perm -004 -o -type d ! -perm -005 \) -print -quit) || handoff_refuse READBACK
test -z "$bad" || handoff_refuse READBACK
bad=$(find -P "$world" -xdev \( ! -uid "$uid" -o ! -gid "$gid" \) -print -quit) || handoff_refuse READBACK
test -z "$bad" || handoff_refuse READBACK
read -r entries bytes <<< "$bounds"
printf 'TLC_264_WORLD_HANDOFF_PASS entries=%s bytes=%s restricted_before=%s\n' "$entries" "$bytes" "$restricted"
exit "$child_rc"
'''

def need(v):
 if not v:raise RuntimeError('fixture guard refused')
def sha(p):
 need(p.is_file() and not p.is_symlink())
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verified(pins):
 for f,h in pins.items():need(sha(f)==h)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise RuntimeError('unexpected fetch redirect')
def fetch(url,host,cap):
 parsed=urlparse(url)
 need(parsed.scheme=='https' and parsed.netloc==host and not parsed.query and not parsed.fragment)
 with urllib.request.build_opener(NoRedirect).open(
      urllib.request.Request(url,headers={'User-Agent':'TLC reviewed synthetic fixture/1.0'}),timeout=30) as f:
  raw=f.read(cap+1);need(len(raw)<=cap);return raw
def exclusive(p,data):
 with p.open('xb') as f:f.write(data)

def digest_bytes(raw,hash_name):return hashlib.new(hash_name,raw).hexdigest()
class MetadataRefused(RuntimeError):
 def __init__(self,stage):
  self.stage=stage
  super().__init__('metadata guard refused')

def metadata(p,mid,version):
 # No extraction/class execution. All stage names are fixed internal labels.
 stage='zip_entries'
 try:
  with ZipFile(p) as z:
   entries=z.infolist();need(len(entries)<=50000)
   names=[e.filename for e in entries];need(len(set(names))==len(names))
   stage='toml'
   toml=z.getinfo('META-INF/neoforge.mods.toml');need(toml.file_size<=131072)
   d=tomllib.loads(z.read(toml).decode('utf-8'))
   stage='loader';need(d.get('modLoader')==('lowcodefml' if mid=='aeronautics_bundled' else 'javafml'))
   stage='identity'
   mods=d.get('mods',[])
   def concrete(m):
    v=m.get('version')
    if v=='${file.jarVersion}':
     mf=z.getinfo('META-INF/MANIFEST.MF');need(mf.file_size<=131072)
     # Only an unambiguous main-section Implementation-Version is accepted.
     section=z.read(mf).decode('utf-8').replace('\r\n','\n').split('\n\n',1)[0]
     section=section.replace('\n ','')
     values=[l.split(': ',1)[1] for l in section.splitlines() if l.startswith('Implementation-Version: ')]
     need(len(values)==1);v=values[0]
    return v
   need(len([m for m in mods if m.get('modId')==mid and concrete(m)==version])==1)
   stage='dependencies'
   deps=d.get('dependencies',{}).get(mid,[]);need(isinstance(deps,list))
   for entry in deps:
    need(isinstance(entry,dict) and bool(re.fullmatch('[a-z0-9_]{2,64}',entry.get('modId','')))
        and entry.get('side','BOTH') in ('CLIENT','SERVER','BOTH')
        and isinstance(entry.get('versionRange',''),str))
   # NeoForge validates version ranges/required dependency satisfaction at server load.
   stage='dimensions'
   dimensions=[]
   for name in names:
    m=re.fullmatch(r'data/([a-z0-9_.-]+)/dimension/([a-z0-9_./-]+)\.json',name)
    if m:
     need('..' not in m[2] and z.getinfo(name).file_size<=1048576)
     need(isinstance(json.loads(z.read(name)),dict))
     dimensions.append(m[1]+':'+m[2])
   return dimensions,len(deps)
 except Exception:
  raise MetadataRefused(stage) from None

RAPIER_JAR='META-INF/jarjar/dev.ryanhcode.sable.sable-sable_rapier-1.21.1-2.0.6.jar'
RAPIER_FRAME='natives/sable_rapier/sable_rapier_binaries.zip.l4z'
RAPIER_JAR_SHA256='0f0ec5f9a0cdbff937fb36542eb568988f27e6eb7f848cb4df35ad202ced53a7'
RAPIER_FRAME_SHA256='986d1edc78a943ec46cc4aab27844cff92c49f85cd3d7d3e6fb4341da3dd03ae'

def check_rapier_archive(raw):
 # Match the exact previously decompressed and inspected source of the expected ELF.
 # Never extract executable materials on the host. Child extracts inside the exact tmpfs.
 def one(z,name,maximum):
  matches=[e for e in z.infolist() if e.filename==name]
  need(len(matches)==1 and 0<matches[0].file_size<=maximum)
  with z.open(matches[0]) as stream:
   b=stream.read(maximum+1)
  need(len(b)==matches[0].file_size and len(b)<=maximum)
  return b
 with ZipFile(io.BytesIO(raw)) as z:
  native_jar=one(z,RAPIER_JAR,16<<20)
 need(digest_bytes(native_jar,'sha256')==RAPIER_JAR_SHA256)
 with ZipFile(io.BytesIO(native_jar)) as z:
  frame=one(z,RAPIER_FRAME,16<<20)
 need(len(frame)==9072872 and digest_bytes(frame,'sha256')==RAPIER_FRAME_SHA256)
 print('TLC_264_RAPIER_ARCHIVE_PIN_PASS',flush=True)

def prefetch(lab,java):
 global STAGE
 d=lab/'installed';d.mkdir()
 jar=d/'installer.jar'
 exclusive(jar,fetch(INSTALLER,'maven.neoforged.net',32<<20));need(sha(jar)==INSTALLER_HASH)
 with (lab/'install-private.log').open('xb') as f:
  q=subprocess.run([str(java/'bin/java'),'-jar','installer.jar','--installServer'],cwd=d,stdin=subprocess.DEVNULL,
      stdout=f,stderr=subprocess.STDOUT,timeout=420,
      env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
 need(q.returncode==0 and (d/ARGS).is_file() and sha(jar)==INSTALLER_HASH)
 STAGE='fml_gamedir_static'
 # Same materialized install later copied/pinned read-only; helper only disassembles JARs.
 import check_fml_gamedir
 check_fml_gamedir.main(['check_fml_gamedir.py',str(d),str((java/'bin/java').resolve())])
 STAGE='mod_prefetch'
 mods=lab/'core';mods.mkdir()
 dims=set();dependency_count=0;add_on_dims=set()
 for name,mid,version,size,h1,h512,url in PINS:
  stage='download'
  try:
   raw=fetch(url,'cdn.modrinth.com',64<<20)
   stage='integrity'
   need(len(raw)==size and digest_bytes(raw,'sha1')==h1 and digest_bytes(raw,'sha512')==h512)
   if mid=='sable':
    stage='rapier_archive_pin';check_rapier_archive(raw)
   stage='staging';p=mods/name;exclusive(p,raw)
   ds,n=metadata(p,mid,version)
  except MetadataRefused as refused:
   print(f'TLC_264 PREFLIGHT_REFUSED artifact={mid} stage={refused.stage}',flush=True)
   raise
  except Exception:
   print(f'TLC_264 PREFLIGHT_REFUSED artifact={mid} stage={stage}',flush=True)
   raise
  dims.update(ds);dependency_count+=n
  if mid in ('create_aeronauten','dimensional_sable'):add_on_dims.update(ds)
 need(len(dims)<=128)
 print(f'TLC_264 PREFLIGHT artifacts=5 dependency_entries={dependency_count} top_level_dimensions={len(dims)} addon_dimensions={len(add_on_dims)}',flush=True)
 return d,mods,sorted(dims),len(add_on_dims)

def files(root,limit=256<<20):
 need(root.is_dir() and not root.is_symlink())
 result={};ct=size=0
 for p in sorted(root.rglob('*')):
  ct+=1;need(ct<=4096)
  st=p.lstat();need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode))
  if stat.S_ISREG(st.st_mode):
   size+=st.st_size;need(size<=limit and st.st_size<=64<<20 and st.st_nlink==1);result[p.relative_to(root).as_posix()]=p
 return result
def index(root,limit=256<<20):return {n:sha(p) for n,p in files(root,limit).items()}

class WorldAuditRefused(RuntimeError):
 def __init__(self,reason):
  self.reason=reason
  super().__init__('world audit refused')
def world_need(value,reason):
 if not value:raise WorldAuditRefused(reason)
def world_index_checked(root):
 # Independent outside verifier: same old file limits, plus exact dedicated
 # ownership/readback and handoff aggregate consistency. No raw filenames.
 result={};ct=size=0
 try:
  st=root.lstat()
  world_need(root.resolve()==root and stat.S_ISDIR(st.st_mode),'world_path')
  world_need((st.st_uid,st.st_gid)==(61064,61064),'world_owner')
  world_need((st.st_mode&0o005)==0o005,'world_mode')
  for p in sorted(root.rglob('*')):
   ct+=1;world_need(ct<=4096,'world_entry_bound')
   st=p.lstat()
   world_need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode),'world_entry_type')
   world_need((st.st_uid,st.st_gid)==(61064,61064),'world_owner')
   if stat.S_ISDIR(st.st_mode):
    world_need((st.st_mode&0o005)==0o005,'world_mode')
   else:
    world_need((st.st_mode&0o004)==0o004,'world_mode')
    world_need(st.st_nlink==1,'world_hardlink')
    size+=st.st_size
    world_need(size<=256<<20 and st.st_size<=64<<20,'world_size_bound')
    result[p.relative_to(root).as_posix()]=sha(p)
 except PermissionError:raise WorldAuditRefused('world_read_access') from None
 except OSError:raise WorldAuditRefused('world_io') from None
 return result,ct,size

def build(lab,java,d):
 # Exact NeoForge #222 classpath recipe, no Gradle launch or moddev runtime remapping.
 lines=(d/ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
 fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
 'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[d/x for x in fixed+(module+':'+legacy).split(':')]
 need(all(p.is_file() and p.resolve().is_relative_to(d) for p in refs))
 classes=lab/'classes';classes.mkdir()
 with (lab/'compile-private.log').open('xb') as f:
  q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(classes),str(J)],
    stdout=f,stderr=subprocess.STDOUT,timeout=120)
 need(q.returncode==0)
 cs=files(classes,8<<20)
 need('fr/tlc/proof/SpaceRuntimeProof.class' in cs and all(n.endswith('.class') and n.startswith('fr/tlc/proof/SpaceRuntimeProof') for n in cs))
 proof=lab/'tlc-space-proof.jar'
 with ZipFile(proof,'x',compression=ZIP_DEFLATED) as z:
  for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
  z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
 return proof

def mk(lab,d,mods,proof):
 nonce=secrets.token_hex(16); root=lab/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
 shutil.copytree(d/'libraries',root/'libraries')
 (root/'mods').mkdir();(root/'home').mkdir()
 inputs={}
 for name,*_ in PINS:
  target=root/'mods'/name;shutil.copyfile(mods/name,target);inputs[target]=sha(mods/name)
 shutil.copyfile(proof,root/'mods'/proof.name);inputs[root/'mods'/proof.name]=sha(proof)
 verified(inputs)
 properties={'level-name':WORLD,'level-seed':'424264','level-type':'minecraft:normal','generate-structures':'true','server-ip':'127.0.0.1',
  'server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
  'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','view-distance':'3','simulation-distance':'3','max-players':'1'}
 for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties.items()),'ops.json':'[]\n','whitelist.json':'[]\n',
       '.tlc-264-proof':f'TLC_SPACE_264_V1\n{nonce}\n','eula.txt':'eula=true\n'}.items():exclusive(root/n,raw.encode())
 need(not (root/WORLD).exists())
 return root,nonce,inputs

def run(root,nonce,dims,java,immutable,jail):
 cmd=['timeout','--kill-after=10s','180s','sudo','-n','unshare','--net','--pid','--mount','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-space','61064','61064',str(jail),str(java),str(root),nonce,','.join(dims),str(immutable)]
 log=root.parent/'proof-private.log'; began=time.monotonic(); abort=False
 def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20))
 with log.open('xb') as out:
  proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit)
  try:
   while proc.poll() is None:
    if log.stat().st_size>8<<20 or time.monotonic()-began>195:abort=True;break
    files(root,512<<20) # Polling threshold, not a filesystem quota.
    time.sleep(.5)
  finally:
   if proc.poll() is None:
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=12)
    except subprocess.TimeoutExpired:
     try:os.killpg(proc.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     proc.wait(timeout=10)
 with log.open('rb') as f:raw=f.read((8<<20)+1)
 return validate_dedicated(raw,proc.returncode,abort,dims)

ELF_TARGETS=('BASH','SETPRIV','JAVABIN','JVM','LIBJAVA','LIBJLI','LIBNET','LIBNIO','LIBZIP',
 'LIBVERIFY','LIBJIMAGE','LIBINSTRUMENT','LIBMANAGEMENT')
ELF_REASONS=('TARGET_MISSING','TARGET_BIND','TARGET_PATH','LDD_EXIT','DEP_MISSING','DEP_PARSE','DEP_PATH','DEP_BIND')
JAIL_MARKS=(
 'TLC_264_JAIL_STEP namespace','TLC_264_JAIL_STEP mounts','TLC_264_RAPIER_TMPFS_READY','TLC_264_JAIL_STEP elf',
 *(f'TLC_264_ELF_TARGET {target}' for target in ELF_TARGETS),'TLC_264_JAIL_STEP proc',
 'TLC_264_NAMESPACE_LOOPBACK_ONLY','TLC_264_JAIL_TRANSIENT_UID','TLC_264_JAIL_STEP identity',
 'TLC_264_UID_DROPPED','TLC_264_JAIL_STEP_fd','TLC_264_JAIL_STEP_readonly',
 'TLC_264_JAIL_STEP_args_access','TLC_264_INPUTS_READONLY','TLC_264_JAIL_STEP_dedicated_exec')
PROOF_STEPS=tuple('TLC_264_PROOF_STEP '+step for step in
 ('game_directory','constructed','server_event','exact_mods','dedicated_policy','world_scope','dimension_registry'))

def validate_dedicated(raw,rc,aborted,dimensions):
 lines=raw.decode('utf-8','replace').splitlines()
 marks=tuple(line for line in lines if line.startswith(('TLC_264_JAIL_STEP','TLC_264_ELF_TARGET','TLC_264_NAMESPACE','TLC_264_JAIL_TRANSIENT','TLC_264_UID','TLC_264_INPUTS','TLC_264_RAPIER_TMPFS_READY')))
 # Only known constant labels cross the log boundary. Incomplete prefix is diagnostic, not success.
 prefix=0
 for a,b in zip(marks,JAIL_MARKS):
  if a!=b:break
  prefix+=1
 if prefix:
  print(JAIL_MARKS[prefix-1],flush=True)
 refusals=[line for line in lines if line.startswith('TLC_264_ELF_REFUSED')]
 if len(refusals)==1:
  label=re.fullmatch(r'TLC_264_ELF_REFUSED target=([A-Z]+) reason=([A-Z_]+)',refusals[0])
  if label and label[1] in ELF_TARGETS and label[2] in ELF_REASONS:
   print(f'TLC_264_ELF_REFUSED target={label[1]} reason={label[2]}',flush=True)
 proof=tuple(line[line.index('TLC_264_PROOF_STEP '):].strip() for line in lines if 'TLC_264_PROOF_STEP ' in line)
 proof_idx=[i for i,line in enumerate(lines) if 'TLC_264_PROOF_STEP ' in line]
 proof_prefix=0
 for a,b in zip(proof,PROOF_STEPS):
  if a!=b:break
  proof_prefix+=1
 if proof_prefix:print(PROOF_STEPS[proof_prefix-1],flush=True)
 result=[line[line.index('TLC_264 '):].strip() for line in lines if 'TLC_264 ' in line]
 match=re.fullmatch(r'TLC_264 PASS started=1 mods=5 static_dimensions=([0-9]{1,3}) loaded_dimensions=([0-9]{1,3}) players=0',result[0]) if len(result)==1 else None
 rapier_post=[i for i,line in enumerate(lines) if line=='TLC_264_RAPIER_POSTCHECK_PASS']
 rapier_refusal=lines.count('TLC_264_RAPIER_POSTCHECK_REFUSED')
 handoffs=[(i,line) for i,line in enumerate(lines) if line.startswith('TLC_264_WORLD_HANDOFF_PASS')]
 handoff_refusals=[line for line in lines if line.startswith('TLC_264_WORLD_HANDOFF_REFUSED')]
 handoff=re.fullmatch(r'TLC_264_WORLD_HANDOFF_PASS entries=([0-9]{1,4}) bytes=([0-9]{1,9}) restricted_before=([0-9]{1,4})',handoffs[0][1]) if len(handoffs)==1 else None
 handoff_values=tuple(map(int,handoff.groups())) if handoff else ()
 handoff_ok=bool(handoff_values and 0<handoff_values[0]<=4096 and 0<handoff_values[1]<=256<<20 and 0<=handoff_values[2]<=handoff_values[0]+1)
 if len(handoff_refusals)==1:
  label=re.fullmatch(r'TLC_264_WORLD_HANDOFF_REFUSED reason=(PATH|MOUNT|TYPE|OWNER|LINK|BOUNDS|MODE|READBACK)',handoff_refusals[0])
  if label:print(f'TLC_264_WORLD_HANDOFF_REFUSED reason={label[1]}',flush=True)
 ok=(handoff_ok and not handoff_refusals and len(rapier_post)==1 and not rapier_refusal and not aborted and rc==0 and len(raw)<=8<<20 and marks==JAIL_MARKS and not refusals
     and proof==PROOF_STEPS and match is not None and int(match[1])==len(dimensions)
     and max(3,len(dimensions))<=int(match[2])<=128
     and not re.search(rb'joined the game|logged in with entity id',raw,re.I)
     and lines.index(JAIL_MARKS[-1])<proof_idx[0]<=proof_idx[-1]<next(i for i,line in enumerate(lines) if 'TLC_264 ' in line)<rapier_post[0]<handoffs[0][0])
 if not ok:
  child=str(rc) if type(rc) is int and -127<=rc<=255 else 'unknown'
  print(f'TLC_264_DEDICATED_CHILD exit={child} bounded_abort={int(bool(aborted))} log_oversize={int(len(raw)>8<<20)}',flush=True)
  categories=(
   ('argfile_open',bool(re.search(rb'(?:could not open|no such file).*unix_args[.]txt',raw,re.I))),
   ('jni',b'UnsatisfiedLinkError' in raw),
   ('class_definition',bool(re.search(rb'NoClassDefFoundError|ClassNotFoundException',raw))),
   ('module_access',bool(re.search(rb'InaccessibleObjectException|IllegalAccessError',raw))),
   ('filesystem_access',bool(re.search(rb'AccessDeniedException|Permission denied|Read-only file system',raw))),
   ('fatal_signal',bool(re.search(rb'SIGILL|SIGSEGV|SIGBUS',raw))),
   ('rapier_postcheck',len(rapier_post)!=1 or bool(rapier_refusal)),
   ('world_handoff',not handoff_ok or bool(handoff_refusals)),
   ('proof_sequence',proof!=PROOF_STEPS),
   ('namespace_or_jail',prefix<len(JAIL_MARKS)),
   ('jvm_boot',bool(re.search(rb'Error occurred during initialization of (?:VM|boot layer)|Could not create the Java Virtual Machine',raw))),
   ('mod_loader',bool(re.search(rb'ModLoadingException|Mod loading error|Missing or unsupported mandatory dependencies',raw,re.I))),
   ('dimension_registry',bool(re.search(rb'Failed to load registries|Failed to load datapacks|Unbound values in registry',raw,re.I))),
   ('proof_refused','TLC_264 REFUSED' in result),
   ('stop_or_exit',match is not None and rc!=0),
   ('process_timeout',aborted or rc in (124,137)),
   ('log_bound',len(raw)>8<<20))
  names=','.join(k for k,found in categories if found) or 'unclassified'
  print(f'TLC_264_DEDICATED_NOT_PROVEN categories={names}',flush=True)
 need(ok)
 print('TLC_264_RAPIER_POSTCHECK_PASS',flush=True)
 print(f'TLC_264_WORLD_HANDOFF_PASS entries={handoff_values[0]} bytes={handoff_values[1]} restricted_before={handoff_values[2]}',flush=True)
 print(f'TLC_264 PASS started=1 mods=5 static_dimensions={int(match[1])} loaded_dimensions={int(match[2])} players=0',flush=True)
 return handoff_values

STAGE='entry'

def main():
 global STAGE
 need(os.environ.get('TLC_264_ARMED')=='yes' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
   and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and os.environ.get('GITHUB_REF')=='refs/heads/ci/264-space-world-handoff-once' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and os.getuid()!=0 and len(sys.argv)==2)
 os.umask(0o077)
 lab=Path(sys.argv[1]);need(lab.resolve()==lab and lab.is_dir() and not list(lab.iterdir()))
 java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
 (lab/'home').mkdir()
 STAGE='prefetch'
 d,mods,dims,addon_count=prefetch(lab,java)
 STAGE='proof_package';proof=build(lab,java,d)
 print('TLC_264_PROOF_PACKAGE_PASS',flush=True)
 STAGE='libraries_index';lib=index(d/'libraries',900<<20)
 STAGE='fixture_copy';root,nonce,inputs=mk(lab,d,mods,proof)
 need(index(root/'libraries',900<<20)==lib)
 print('TLC_264_FIXTURE_COPY_PASS',flush=True)
 need(os.uname().machine=='x86_64')
 STAGE='uid_preflight'
 # Reserve a distinct numeric identity only on this dedicated hosted VM.
 need(61064 not in (os.getuid(),os.getgid()))
 for db in ('passwd','group'):
  need(subprocess.run(['getent',db,'61064'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==2)
 need('61064' not in subprocess.check_output(['ps','-eo','uid='],text=True).split())
 STAGE='immutable_hash';immutable=lab/('immutable-'+nonce);immutable.mkdir()
 for directory in ('libraries','mods'):
  (root/directory).rename(immutable/directory);(root/directory).mkdir()
 immutable_pins={immutable/'mods'/p.name:h for p,h in inputs.items()}
 verified(immutable_pins);need(index(immutable/'libraries',900<<20)==lib)
 jail=lab/('jail-'+nonce);jail.mkdir()
 print('TLC_264_IMMUTABLE_HASH_PASS',flush=True)
 STAGE='dedicated';handoff=run(root,nonce,dims,java,immutable,jail)
 STAGE='verify_after_jail_mods';verified(immutable_pins)
 print('TLC_264_AFTER_JAIL_MODS_PASS',flush=True)
 STAGE='verify_after_jail_libraries';need(index(immutable/'libraries',900<<20)==lib)
 print('TLC_264_AFTER_JAIL_LIBRARIES_PASS',flush=True)
 STAGE='verify_after_jail_mount';need(not list(jail.iterdir()))
 print('TLC_264_AFTER_JAIL_MOUNT_PASS',flush=True)
 STAGE='verify_after_jail_world_index'
 try:world,entries,size=world_index_checked(root/WORLD)
 except WorldAuditRefused as refusal:
  print(f'TLC_264_AFTER_JAIL_WORLD_REFUSED reason={refusal.reason}',flush=True)
  raise
 STAGE='verify_after_jail_world_handoff';need((entries,size)==handoff[:2])
 STAGE='verify_after_jail_level_dat';need('level.dat' in world)
 STAGE='verify_after_jail_player_files';need(not any(p.split('/')[0] in ('playerdata','advancements','stats') for p in world))
 print(f'TLC_264_AFTER_JAIL_WORLD_PASS entries={entries} bytes={size} files={len(world)}',flush=True)
 print(f'TLC_264 COMPLETE clean_exit=1 addon_static_dimensions={addon_count}',flush=True)

if __name__=='__main__':
 try:main()
 except Exception:
  print(f'TLC_264 NOT_PROVEN stage={STAGE}',file=sys.stderr)
  raise SystemExit(2)
