#!/usr/bin/env python3
"""Inert v4 jail preflight; never fetch or run mods or start Minecraft."""
import hashlib, json, os, re, resource, secrets, shutil, signal, stat, tomllib, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

B=Path(__file__).resolve().parent
S=B.parent.parent
J=B/'SpaceRuntimeProof.java'
INERT_NAMES=tuple(f"tlc-inert-{i}.jar" for i in range(5))
STAGE="entry"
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
exec env -i HOME="$target/home" JAVA_HOME=/java PATH=/java/bin LANG=C.UTF-8 TZ=UTC \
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
    test -r libraries/net/neoforged/neoforge/21.1.268/unix_args.txt
    jars=(mods/*.jar); test "${#jars[@]}" = 6
    printf "%s\n" TLC_264_INPUTS_READONLY
    printf "%s\n" TLC_264_JAIL_STEP_java_version
    exec /java/bin/java -Djava.io.tmpdir=/tmp -version
  ' jail "$target" "$nonce" "$dims"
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

def prefetch(lab,java):
 global STAGE
 STAGE='installer_fetch'
 d=lab/'installed';d.mkdir()
 jar=d/'installer.jar'
 exclusive(jar,fetch(INSTALLER,'maven.neoforged.net',32<<20));need(sha(jar)==INSTALLER_HASH)
 STAGE='installer'
 with (lab/'install-private.log').open('xb') as f:
  q=subprocess.run([str(java/'bin/java'),'-jar','installer.jar','--installServer'],cwd=d,stdin=subprocess.DEVNULL,
      stdout=f,stderr=subprocess.STDOUT,timeout=420,
      env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
 need(q.returncode==0 and (d/ARGS).is_file() and sha(jar)==INSTALLER_HASH)
 mods=lab/'core';mods.mkdir()
 for name in INERT_NAMES:
  with ZipFile(mods/name,'x') as z:
   z.writestr(ZipInfo('TLC-INERT.txt',(1980,1,1,0,0,0)),b'Not a Minecraft mod or executable.\n')
 print('TLC_264_PREFLIGHT_INPUTS_INERT count=5',flush=True)
 return d,mods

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

def build(lab,java,d):
 global STAGE
 STAGE='classpath'
 # Exact NeoForge #222 classpath recipe, no Gradle launch or moddev runtime remapping.
 lines=(d/ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
 fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
 'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[d/x for x in fixed+(module+':'+legacy).split(':')]
 need(all(p.is_file() and p.resolve().is_relative_to(d) for p in refs))
 STAGE='javac'
 classes=lab/'classes';classes.mkdir()
 with (lab/'compile-private.log').open('xb') as f:
  q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(classes),str(J)],
    stdout=f,stderr=subprocess.STDOUT,timeout=120)
 need(q.returncode==0)
 STAGE='class_inventory'
 cs=files(classes,8<<20)
 need('fr/tlc/proof/SpaceRuntimeProof.class' in cs and all(n.endswith('.class') and n.startswith('fr/tlc/proof/SpaceRuntimeProof') for n in cs))
 STAGE='proof_jar'
 proof=lab/'tlc-space-proof.jar'
 with ZipFile(proof,'x',compression=ZIP_DEFLATED) as z:
  for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
  z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
 with ZipFile(proof) as z:
  need(sorted(z.namelist())==['META-INF/neoforge.mods.toml','fr/tlc/proof/SpaceRuntimeProof.class'])
 return proof

def mk(lab,d,mods,proof):
 nonce=secrets.token_hex(16); root=lab/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
 shutil.copytree(d/'libraries',root/'libraries')
 (root/'mods').mkdir();(root/'home').mkdir()
 inputs={}
 for name in INERT_NAMES:
  target=root/'mods'/name;shutil.copyfile(mods/name,target);inputs[target]=sha(mods/name)
 shutil.copyfile(proof,root/'mods'/proof.name);inputs[root/'mods'/proof.name]=sha(proof)
 verified(inputs)
 # No EULA, server configuration, mod activation, or Minecraft invocation.
 need(not (root/WORLD).exists())
 return root,nonce,inputs

def run(root,nonce,java,immutable,jail):
 cmd=['timeout','--kill-after=10s','180s','sudo','-n','unshare','--net','--pid','--mount','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-space','61064','61064',str(jail),str(java),str(root),nonce,'',str(immutable)]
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
 validate_jail(raw,proc.returncode,abort)

ELF_TARGETS=('BASH','SETPRIV','JAVABIN','JVM','LIBJAVA','LIBJLI','LIBNET','LIBNIO','LIBZIP',
 'LIBVERIFY','LIBJIMAGE','LIBINSTRUMENT','LIBMANAGEMENT')
ELF_REASONS=('TARGET_MISSING','TARGET_BIND','TARGET_PATH','LDD_EXIT','DEP_MISSING','DEP_PARSE','DEP_PATH','DEP_BIND')
JAIL_MARKS=(
 'TLC_264_JAIL_STEP namespace','TLC_264_JAIL_STEP mounts','TLC_264_JAIL_STEP elf',
 *(f'TLC_264_ELF_TARGET {target}' for target in ELF_TARGETS),'TLC_264_JAIL_STEP proc',
 'TLC_264_NAMESPACE_LOOPBACK_ONLY','TLC_264_JAIL_TRANSIENT_UID','TLC_264_JAIL_STEP identity',
 'TLC_264_UID_DROPPED','TLC_264_JAIL_STEP_fd','TLC_264_JAIL_STEP_readonly',
 'TLC_264_INPUTS_READONLY','TLC_264_JAIL_STEP_java_version')
def validate_jail(raw,rc,aborted):
 lines=raw.decode('utf-8','replace').splitlines()
 marks=tuple(line for line in lines if line.startswith(('TLC_264_JAIL_STEP','TLC_264_ELF_TARGET','TLC_264_NAMESPACE','TLC_264_JAIL_TRANSIENT','TLC_264_UID','TLC_264_INPUTS')))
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
 versions=sum(bool(re.fullmatch(r'(?:openjdk|java) version "21(?:\.[0-9]{1,4}){0,3}(?:[-+][A-Za-z0-9.-]{1,24})?"(?: [0-9]{4}-[0-9]{2}-[0-9]{2}(?: LTS)?)?',l)) for l in lines)
 need(not aborted and rc==0 and len(raw)<=8<<20 and marks==JAIL_MARKS and versions==1 and not refusals)
 print('TLC_264_JAVA_VERSION_PASS major=21',flush=True)

def main():
 global STAGE
 need(os.environ.get('TLC_264_JAIL_PREFLIGHT_ARMED')=='yes' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
   and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and os.environ.get('GITHUB_REF')=='refs/heads/ci/264-jail-elf-preflight-once' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and os.getuid()!=0 and len(sys.argv)==2)
 os.umask(0o077)
 lab=Path(sys.argv[1]);need(lab.resolve()==lab and lab.is_dir() and not list(lab.iterdir()))
 java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
 (lab/'home').mkdir()
 d,mods=prefetch(lab,java); proof=build(lab,java,d)
 print('TLC_264_PROOF_PACKAGE_PASS classes=1',flush=True)
 STAGE='libraries_index'
 lib=index(d/'libraries',900<<20)
 STAGE='fixture_copy'
 root,nonce,inputs=mk(lab,d,mods,proof)
 need(index(root/'libraries',900<<20)==lib)
 print('TLC_264_FIXTURE_COPY_PASS',flush=True)
 STAGE='uid_preflight'
 # Reserve a distinct numeric identity only on this dedicated hosted VM.
 need(61064 not in (os.getuid(),os.getgid()))
 for db in ('passwd','group'):
  need(subprocess.run(['getent',db,'61064'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==2)
 need('61064' not in subprocess.check_output(['ps','-eo','uid='],text=True).split())
 STAGE='immutable_hash'
 immutable=lab/('immutable-'+nonce);immutable.mkdir()
 for directory in ('libraries','mods'):
  (root/directory).rename(immutable/directory);(root/directory).mkdir()
 immutable_pins={immutable/'mods'/p.name:h for p,h in inputs.items()}
 verified(immutable_pins);need(index(immutable/'libraries',900<<20)==lib)
 jail=lab/('jail-'+nonce);jail.mkdir()
 print('TLC_264_IMMUTABLE_HASH_PASS',flush=True)
 STAGE='jail'
 run(root,nonce,java,immutable,jail)
 STAGE='verify_after_jail';verified(immutable_pins)
 need(index(immutable/'libraries',900<<20)==lib and not list(jail.iterdir()))
 need(not (root/WORLD).exists())
 print('TLC_264_JAIL_PREFLIGHT_COMPLETE java=21 mods_executed=0 minecraft=0',flush=True)

if __name__=='__main__':
 try:main()
 except Exception as e:
  category='timeout' if isinstance(e,subprocess.TimeoutExpired) else 'os' if isinstance(e,OSError) else 'guard_or_tool'
  print(f'TLC_264_JAIL_PREFLIGHT_REFUSED stage={STAGE} category={category}',file=sys.stderr)
  raise SystemExit(2)

