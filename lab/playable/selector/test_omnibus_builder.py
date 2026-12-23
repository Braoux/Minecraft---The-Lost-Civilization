"""Pure in-memory tests only; synthetic inputs and no filesystem/network/runtime."""
import hashlib,io,json,stat,unittest,zipfile
from copy import deepcopy
from omnibus_builder import build,Refused
def meta(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def make_zip(entries):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        for name,data,mode in entries:
            i=zipfile.ZipInfo(name);i.create_system=3;i.external_attr=mode<<16;z.writestr(i,data)
    return stream.getvalue()
def fixture(entries=None):
    if entries is None:entries=[("launch.py",b"never execute",stat.S_IFREG|0o644),("pack.mrpack",b"synthetic",stat.S_IFREG|0o644)]
    archive=make_zip(entries);p={"id":"synthetic","archive":meta(archive),"files":{name:meta(data) for name,data,_ in entries}}
    cat=json.dumps({"schema":1,"profiles":[p]},sort_keys=True).encode()
    source={"profiles.json":cat,"selector.py":b'CATALOG_SHA="'+meta(cat)["sha256"].encode()+b'"\n',"Ouvrir-Selecteur.cmd":b"synthetic","README.md":b"synthetic","session_report.py":b"synthetic reporter","report_receipt.py":b"synthetic receiver","README-SESSION-REPORT.md":b"synthetic guide"}
    for name,pin in (("session_report.py",b"REPORTER_SHA"),("report_receipt.py",b"RECEIPT_SHA")):source["selector.py"]+=pin+b'="'+meta(source[name])["sha256"].encode()+b'"\n'
    return source,{n:meta(b) for n,b in source.items()},{"synthetic":archive}
class Tests(unittest.TestCase):
    def bad_entries(self,entries):
        with self.assertRaises(Refused):build(*fixture(entries))
    def test_double_build_and_exact_members(self):
        f=fixture();a=build(*f);b=build(*f);self.assertEqual(a,b)
        with zipfile.ZipFile(io.BytesIO(a)) as z:
            self.assertEqual(len(z.namelist()),9);self.assertEqual(z.read("labs/synthetic/launch.py"),b"never execute")
            self.assertIsNone(z.testzip());self.assertEqual(z.read('session_report.py'),b'synthetic reporter')
    def test_traversal(self):self.bad_entries([("../escape",b"x",stat.S_IFREG)])
    def test_absolute(self):self.bad_entries([("/abs",b"x",stat.S_IFREG)])
    def test_backslash(self):self.bad_entries([("x\\y",b"x",stat.S_IFREG)])
    def test_case_alias(self):self.bad_entries([("Folder/a",b"x",stat.S_IFREG),("folder/b",b"y",stat.S_IFREG)])
    def test_file_directory_alias(self):self.bad_entries([("foo",b"x",stat.S_IFREG),("foo/bar",b"y",stat.S_IFREG)])
    def test_link(self):self.bad_entries([("link.py",b"elsewhere",stat.S_IFLNK|0o777)])
    def test_reserved_windows(self):self.bad_entries([("COM1.txt",b"x",stat.S_IFREG)])
    def test_duplicate(self):self.bad_entries([("a",b"x",stat.S_IFREG),("a",b"y",stat.S_IFREG)])
    def test_modified_input(self):
        s,p,a=fixture();a["synthetic"]+=b"x"
        with self.assertRaises(Refused):build(s,p,a)
    def test_missing_archive(self):
        s,p,a=fixture()
        with self.assertRaises(Refused):build(s,p,{})
    def test_extra_archive(self):
        s,p,a=fixture();a["other"]=a["synthetic"]
        with self.assertRaises(Refused):build(s,p,a)
    def test_wrong_selector_pin(self):
        s,p,a=fixture();s["selector.py"]+=b"x"
        with self.assertRaises(Refused):build(s,p,a)
    def test_unknown_member(self):
        s,p,a=fixture();cat=json.loads(s["profiles.json"]);cat["profiles"][0]["files"].pop("pack.mrpack");s["profiles.json"]=json.dumps(cat).encode()
        lines=s['selector.py'].splitlines(keepends=True)
        s['selector.py']=b'CATALOG_SHA="'+meta(s['profiles.json'])['sha256'].encode()+b'"\n'+b''.join(lines[1:])
        p={n:meta(b) for n,b in s.items()}
        with self.assertRaises(Refused):build(s,p,a)
    def test_wrong_report_bind(self):
        s,p,a=fixture();s["session_report.py"]+=b"x";p["session_report.py"]=meta(s["session_report.py"])
        with self.assertRaises(Refused):build(s,p,a)
    def test_wrong_catalog_bind(self):
        s,p,a=fixture();s["selector.py"]=b"wrong";p["selector.py"]=meta(s["selector.py"])
        with self.assertRaises(Refused):build(s,p,a)
if __name__=="__main__":unittest.main()
