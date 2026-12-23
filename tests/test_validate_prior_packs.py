import io,struct,unittest,zipfile,zlib,os,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
import validate_prior_packs as A
ROOT=Path("C:/" if os.name=="nt" else "/")
def st(v):
    b=v.encode();return struct.pack('>H',len(b))+b
def comp(rows):
    return b''.join(bytes([t])+st(k)+v for k,t,v in rows)+b'\0'
def nb(rows):
    c=zlib.compressobj(wbits=31);return c.compress(b'\x0a\0\0'+comp(rows))+c.flush()
def strings(xs):
    return b'\x08'+struct.pack('>i',len(xs))+b''.join(map(st,xs))
DV=struct.pack(">i",3955)
def level(e,d):
    return nb([('Data',10,comp([('DataVersion',3,DV),('DataPacks',10,comp([('Enabled',9,strings(e)),('Disabled',9,strings(d))]))]))])
def ctrl(phase,extras=(),kind=3,version=DV):
    return nb([('DataVersion',3,version),('data',10,comp([('contents',10,comp([('state',10,comp([('controller',10,comp(
        [('schema',kind,struct.pack('>i',2) if kind==3 else b'\2'),('plan',8,st('f'*64)),('phase',8,st(phase)),*extras]))]))]))]))])
class Tests(unittest.TestCase):
    def test_controller_disabled_exact(self):
        self.assertFalse(A.controller(ctrl('disabled'),2,'f'*64,DV))
        for bad in (ctrl('armed'),ctrl('held_partial'),ctrl('disabled',[('geometry',1,b'\1')]),ctrl('disabled',kind=1),ctrl('disabled')+b'x',ctrl('disabled',version=struct.pack('>i',1))):
            with self.assertRaises(ValueError):A.controller(bad,2,'f'*64,DV)
    def test_controller_installed_exact(self):
        self.assertTrue(A.controller(ctrl('installed',[('geometry',1,b'\1'),('postflight',1,b'\1')]),2,'f'*64,DV))
        for extra in ([('geometry',1,b'\1')],[('geometry',1,b'\0'),('postflight',1,b'\1')]):
            with self.assertRaises(ValueError):A.controller(ctrl('installed',extra),2,'f'*64,DV)
    def test_enrollment_exact(self):
        e={'file/x.zip','vanilla'};d={'neoforge:example'}
        A.enrollment(level(sorted(e),sorted(d)),e,d)
        for enabled,disabled in [(['vanilla'],sorted(d)),(['vanilla','file/X.zip'],sorted(d)),
                                  (sorted(e),[]),(sorted(e)+['vanilla'],sorted(d))]:
            with self.assertRaises(ValueError):A.enrollment(level(enabled,disabled),e,d)
    def test_zip_content_and_bad_member(self):
        want={str(i):b'pass' for i in range(6)}
        def zipit(items):
            o=io.BytesIO()
            with zipfile.ZipFile(o,'w') as z:
                for k,v in items:z.writestr(k,v)
            return o.getvalue()
        A.compare_zip(zipit(want.items()),want)
        for other in ([(k,b'bad' if k=='0' else v) for k,v in want.items()],list(want.items())+[('extra',b'x')]):
            with self.assertRaises(ValueError):A.compare_zip(zipit(other),want)
    def test_catalog_duplicates_and_explicit_builtin(self):
        r=dict(name='x.zip',namespace='tlc_old',plan_path=str(ROOT/'plan'),plan_sha256='a'*64,zip_path=str(ROOT/'pack'),zip_sha256='b'*64)
        c=dict(schema=1,new_namespace='tlc_new',prior=[r],builtin_enabled=['vanilla'],builtin_disabled=[])
        A.catalog(c)
        for bad in ({**c,'prior':[r,r]},{**c,'new_namespace':'tlc_old'},{**c,'builtin_enabled':[]},
                    {**c,'builtin_enabled':['vanilla','file/extra']},{**c,'prior':[{**r,'name':'X.zip'}]}):
            with self.assertRaises(ValueError):A.catalog(bad)
    def test_strict_lock_and_two_snapshots(self):
        world=(ROOT/"fixture").resolve()
        c=dict(schema=1,new_namespace="tlc_future",prior=[],builtin_enabled=["vanilla"],builtin_disabled=[])
        path=ROOT/"catalog.json";r=__import__('json').dumps(c).encode()
        ident=(("/catalog.json",),(1,2,3,4,5))
        raw=level(["vanilla"],[])
        def good(p,cap):return (r,"catalog") if p==path else (raw,"same-token")
        with patch.object(A,"external",return_value=ident),patch.object(A,"inventory",return_value={"session.lock":None}):
            with self.assertRaises(ValueError):A.verify(world,path,A.sha(r),good,None)
        with patch.object(A,"external",return_value=ident),patch.object(A,"inventory",return_value={}):
            self.assertEqual(A.verify(world,path,A.sha(r),good,None)["prior_packs"],0)
            with self.assertRaises(ValueError):A.verify(world,path,"f"*64,good,None)
            marks=iter(["old","replacement"])
            def drift(p,cap):return (r,"catalog") if p==path else (raw,next(marks))
            with self.assertRaises(ValueError):A.verify(world,path,A.sha(r),drift,None)
    def test_external_reserved_inside_alias_and_collision(self):
        for p in (Path("/world/p.zip"),Path("/archive/PlayerData/p.zip"),Path("relative.zip")):
            with self.assertRaises(ValueError):A.external(p,Path("/world"))
        c={"prior":[{"plan_path":"/a/PLAN.json","zip_path":"/a/plan.json"}]}
        def ext(p,w):return (tuple(x.casefold() for x in p.parts),(1,hash(str(p))))
        with patch.object(A,"external",side_effect=ext):
            with self.assertRaises(ValueError):A.pathset(Path("/world"),Path("/catalog"),c)
if __name__=="__main__":unittest.main()
