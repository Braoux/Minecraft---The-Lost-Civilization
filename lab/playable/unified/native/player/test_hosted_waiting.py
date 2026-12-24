"""Pure exact hosted WAITING orchestration guards. No Docker or network."""
import hashlib,io,ipaddress,json,shutil,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import download_eleven as d
import foundation_diagnostics as diag
import hosted_waiting as w
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
class TestWaiting(unittest.TestCase):
    def test_locked(self):
        self.assertFalse(w.ACTIVATION);self.assertFalse(w.EGRESS_REVIEWED)
        with self.assertRaises(w.Refused):w.gate(None,None)
    def test_expected_artifact_pin(self):
        self.assertEqual(d.APPROVED_EXPORT,w.EXPORT)
        self.assertEqual(d.MEMBERS['seed.tar.gz'][1],w.ARCHIVE_SHA)
        with self.assertRaises(d.Refused):d.decode(b'x')
        self.assertEqual(d.OUTER_SIZE,2390842)
    def test_signed_redirect_no_arbitrary_origin(self):
        self.assertEqual(d.storage_target('https://x.blob.core.windows.net/fixture?sig=example'),'https://x.blob.core.windows.net/fixture?sig=example')
        for bad in ('http://x.blob.core.windows.net/x','https://bad.example/x','https://x.blob.core.windows.net.evil.example/x',
                    'https://name:pw@x.blob.core.windows.net/x','https://x.blob.core.windows.net:80/x','https://x.blob.core.windows.net/x#frag'):
            with self.assertRaises(d.Refused):d.storage_target(bad)
    def test_exact_foundation_prefix(self):
        original=ROOT/'lab/playable/unified/player/foundation/Dockerfile.native'
        self.assertEqual(w.digest(original),w.FOUNDATION_ORIGINAL_PIN)
        actual=(HERE/'Dockerfile.waiting').read_bytes()
        self.assertEqual(w.sha(actual),w.FOUNDATION_PIN)
        prefix=original.read_bytes().split(b'COPY --chown=10000:10000 source /opt/tlc/source',1)[0]
        self.assertEqual(actual,diag.derive(original.read_bytes()));self.assertNotIn(b'COPY ',actual)
    def test_private_activation_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();p=root/'lab/playable/unified/native/player';p.mkdir(parents=True)
            for n in ('smoke_build.py','bridge_waiting.py'):shutil.copyfile(HERE/n,p/n)
            image='sha256:'+'1'*64;w.activate_private(root,image)
            self.assertIn(b'ARMED=True',(p/'smoke_build.py').read_bytes())
            self.assertIn(image.encode(),(p/'smoke_build.py').read_bytes())
            self.assertIn(w.EXPORT['proof_sha256'].encode(),(p/'smoke_build.py').read_bytes())
            self.assertIn(b'BRIDGE_ARMED=True',(p/'bridge_waiting.py').read_bytes())
            self.assertIn(w.EgressScope.encode(),(p/'bridge_waiting.py').read_bytes())
            self.assertIn(b'ARMED=False',(HERE/'smoke_build.py').read_bytes())
            self.assertIn(b'BRIDGE_ARMED=False',(HERE/'bridge_waiting.py').read_bytes())
            with self.assertRaises(w.Refused):w.activate_private(root,image)
    def test_no_overlapping_subnet(self):
        subnet,gateway=w.select_subnet([ipaddress.IPv4Network('172.30.240.0/24')])
        self.assertEqual((subnet,gateway),('172.30.241.0/28','172.30.241.1'))
        with self.assertRaises(w.Refused):w.select_subnet([ipaddress.IPv4Network(n) for n in w.SUBNETS])
    def test_source_copy_rejects_escape(self):
        def archive(name,kind=tarfile.REGTYPE):
            out=io.BytesIO()
            with tarfile.open(fileobj=out,mode='w') as t:
                info=tarfile.TarInfo(name);info.type=kind
                if kind==tarfile.REGTYPE:info.size=1;t.addfile(info,io.BytesIO(b'x'))
                else:info.linkname='outside';t.addfile(info)
            return out.getvalue()
        with tempfile.TemporaryDirectory() as td:
            base=Path(td).resolve()
            with patch.object(w,'command',return_value=archive('valid/file')):
                w.source_copy(base,base/'copy')
            self.assertEqual((base/'copy/valid/file').read_bytes(),b'x')
            for i,(name,kind) in enumerate((('../escape',tarfile.REGTYPE),('.git/config',tarfile.REGTYPE),('link',tarfile.SYMTYPE))):
                with patch.object(w,'command',return_value=archive(name,kind)):
                    with self.assertRaises(w.Refused):w.source_copy(base,base/f'bad{i}')
            self.assertFalse((base/'escape').exists())
    def test_local_context_guard_before_daemon(self):
        bad=[{'Name':'default','Endpoints':{'docker':{'Host':'tcp://remote:2375'}}}]
        with patch.object(w,'command',return_value=json.dumps(bad).encode()) as cmd:
            with self.assertRaises(w.Refused):w.check_local_engine_early()
            self.assertEqual(cmd.call_count,1)
        good=[{'Name':'default','Endpoints':{'docker':{'Host':'unix:///var/run/docker.sock'}}}]
        info={'OSType':'linux','ServerVersion':'28.4.0','Swarm':{'LocalNodeState':'inactive'}}
        with patch.object(w,'command',side_effect=[json.dumps(good).encode(),json.dumps(info).encode()]) as cmd:
            w.check_local_engine_early();self.assertEqual(cmd.call_count,2)
    def test_buildkit_phase_receipts_ignore_xtrace(self):
        raw=b'#8 1.0 + printf %s TLC_FOUNDATION_STAGE base_arch\n#8 1.1 TLC_FOUNDATION_STAGE base_arch\n#8 1.2 + printf %s TLC_FOUNDATION_STAGE base_java\n#8 1.3 TLC_FOUNDATION_STAGE base_java\n#8 4.2 failed to solve: process non-zero code\n'
        self.assertEqual(diag.summarize(raw),('base_java','build_exit','none'))
        self.assertEqual(diag.summarize(b'#3 failed to resolve source metadata for docker.io/foo\n'),('no_run_marker','base_manifest','none'))
        self.assertEqual(diag.summarize(b'#8 1.1 TLC_FOUNDATION_STAGE noble_download\n#8 4.2 curl: (22) secret raw URL\n'),('noble_download','http','none'))
        self.assertEqual(diag.summarize(b'#8 1.1 TLC_FOUNDATION_STAGE ready\n#8 1.2 TLC_FOUNDATION_STAGE base_java\n'),('marker_order','unknown','none'))
        self.assertEqual(diag.summarize(b'x'*17,cap=16),('log_bound','unknown','none'))
    def test_direct_dpkg_shell(self):
        import subprocess
        docker=(HERE/'Dockerfile.waiting').read_text()
        run=docker.split('RUN ',1)[1].split('\n# Hosted',1)[0].replace('\\\n',' ')
        self.assertEqual(subprocess.run(['/bin/sh','-n','-c',run],capture_output=True).returncode,0)
        self.assertNotIn('apt-get',docker)
        self.assertNotIn('--force',docker)
        # Exact pre/post state + metadata guards remain present in the actual RUN.
        for marker in ('before-audit','after-audit','preexisting','cmp added-all expected-all'):
            self.assertIn(marker,docker)
        self.assertEqual(docker.count('dpkg-deb -f'),27)
        self.assertEqual(docker.count('wc -c < '),9)
        self.assertEqual(docker.count('dpkg -i '),3)
        # Exercise only dpkg phases with a synthetic process stub; real install not executed.
        first=docker.index("    && printf '%s\\n' 'TLC_FOUNDATION_STAGE dpkg_phase1'")
        last=docker.index("    && printf '%s\\n' 'TLC_FOUNDATION_STAGE inventory_after'")
        frag='set -eu; '+docker[first:last].strip().removeprefix('&& ').replace('\\\n',' ').strip().removesuffix('\\')
        for fail in (0,1,2,3):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as td:
                root=Path(td);bin=root/'bin';bin.mkdir();calls=root/'calls'
                stub=bin/'dpkg';stub.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CALLS"\ncount=$(wc -l < "$CALLS")\n[ "$count" -ne "$FAIL" ]\n')
                stub.chmod(0o700)
                env={'PATH':str(bin)+':/usr/bin:/bin','FAIL':str(fail),'CALLS':str(calls)}
                result=subprocess.run(['/bin/sh','-c',frag],cwd=root,env=env,capture_output=True)
                self.assertEqual(result.returncode==0,fail==0,result.stderr)
                lines=calls.read_text().splitlines();self.assertEqual(len(lines),fail or 3)
                self.assertEqual([len(x.split())-1 for x in lines], [2,6,1][:fail or 3])
        self.assertEqual(diag.summarize(b'#9 1.0 TLC_FOUNDATION_STAGE dpkg_phase2\n#9 2.0 dpkg: error processing package\n'),('dpkg_phase2','dpkg','none'))
        self.assertEqual(diag.summarize(b'#9 3.0 TLC_FOUNDATION_STAGE inventory_after\n#9 4.0 TLC_FOUNDATION_INSTALL_RESULT dpkg_exact_ok\n#9 5.0 TLC_FOUNDATION_STAGE ready\n'),('ready','unknown','dpkg_exact_ok'))
    def test_inventory_real_dpkg_query_and_c_collation(self):
        import subprocess,re,os
        docker=(HERE/'Dockerfile.waiting').read_text()
        self.assertIn('export LC_ALL=C',docker)
        self.assertEqual(docker.count('LC_ALL=C comm -'),5)
        for command in docker.splitlines():
            if 'dpkg-query -W -f=' in command or 'expected-all' in command:
                self.assertTrue(all(len(m.group(1))==1 for m in re.finditer(r'(\\+)[tn]',command)))
        real=shutil.which('dpkg-query')
        self.assertIsNotNone(real,'real Debian dpkg-query required for source guard')
        def fragment(a,b):
            first=docker.index("    && printf '%s\\n' 'TLC_FOUNDATION_STAGE "+a+"'")
            last=docker.index("    && printf '%s\\n' 'TLC_FOUNDATION_STAGE "+b+"'")
            return 'set -eu; export LC_ALL=C; '+docker[first:last].strip().removeprefix('&& ').replace('\\\n',' ').strip().removesuffix('\\')
        before=fragment('inventory_before','deb_metadata')
        after=fragment('inventory_after','python_version')
        lock=json.loads((ROOT/'lab/playable/unified/player/foundation/foundation-lock.json').read_text())
        added=[(k,v['architecture'],v['version']) for k,v in lock['packages'].items() if k!='ca-certificates']
        base=[('ca-certificates','all','20261130ubuntu0.24.04.1'),('libc6','amd64','2.39-0ubuntu8.7'),('libcurl4t64','amd64','8.5.0-2ubuntu10.6'),('openssl','amd64','3.0.13-0ubuntu3.5'),('zlib1g','amd64','1:1.3.dfsg-3.1ubuntu2')]
        def status(rows):
            return ''.join(f'Package: {name}\nStatus: install ok installed\nArchitecture: {arch}\nVersion: {version}\nMaintainer: Test <test@example.invalid>\nDescription: synthetic fixture\n\n' for name,arch,version in rows)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);bin=root/'bin';bin.mkdir();adm=root/'adm';adm.mkdir()
            q=bin/'dpkg-query';q.write_text('#!/bin/sh\nexec "$REAL_DPKG_QUERY" --admindir="$ADMINDIR" "$@"\n');q.chmod(0o700)
            audit=bin/'dpkg';audit.write_text('#!/bin/sh\n[ "$#" -eq 1 ] && [ "$1" = --audit ] || exit 1\n');audit.chmod(0o700)
            env={'PATH':str(bin)+':/usr/bin:/bin','REAL_DPKG_QUERY':real,'ADMINDIR':str(adm),'LANG':'en_US.UTF-8'}
            def run(frag):
                return subprocess.run(['/bin/sh','-c',frag],cwd=root,env=env,capture_output=True)
            (adm/'status').write_text(status(base))
            r=run(before);self.assertEqual(r.returncode,0,r.stderr)
            # Actual dpkg-query formatting: no literal escape strings, one row per package.
            full=(root/'before-all').read_bytes().splitlines();self.assertEqual(len(full),len(base))
            self.assertTrue(all(x.startswith(b'ii \t') and x.count(b'\t')==3 for x in full))
            available=subprocess.check_output(['locale','-a']).decode().splitlines()
            if any(x.lower().replace('-','')=='en_us.utf8' for x in available):
                old=subprocess.run(['comm','-12',str(root/'before-names'),str(root/'expected-names')],env={**env,'LC_ALL':'en_US.UTF-8'},capture_output=True)
                self.assertNotEqual(old.returncode,0)
            (adm/'status').write_text(status(base+added))
            r=run(after);self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn(b'TLC_FOUNDATION_INSTALL_RESULT dpkg_exact_ok',r.stdout)
            self.assertEqual(len((root/'added-all').read_bytes().splitlines()),9)
            # Real query output negative cases: prior package modified, missing addition, preexisting payload.
            (adm/'status').write_text(status([base[0],('libc6','amd64','2.39-0ubuntu8.8')]+base[2:]+added))
            self.assertNotEqual(run(after).returncode,0)
            (adm/'status').write_text(status(base+added[:-1]))
            self.assertNotEqual(run(after).returncode,0)
            (adm/'status').write_text(status(base+[added[0]]))
            self.assertNotEqual(run(before).returncode,0)
if __name__=='__main__':unittest.main()
