"""Static checks of the test harness; native proof runs only in owned hosted CI."""
import unittest
from pathlib import Path
import tempfile
import graphics_r2_native as n

class NativeTemplateTests(unittest.TestCase):
    def test_all_exact_template_versions(self):
        src=next((n.dev.HERE/'src').rglob('ClientMenuProof.java')).read_text()
        for p in n.PROFILES:
            with self.subTest(p=p):
                out=n.java_source(src,p)
                self.assertIn(n.marker(p),out)
                self.assertNotIn(n.dev.MARK.decode(),out)
                self.assertEqual(p!='fluide', n.PACK in out)
                self.assertEqual(p==n.graphic.LAB, 'mod("ad_astra","1.16.26")' in out)
                self.assertEqual(p=='panorama', 'mod("distanthorizons","3.3.2")' in out)
                for k,v in n.versions(p).items():
                    self.assertIn(f'mod("{k}","{v}")',out)
    def test_local_execution_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError): n.gate(Path(d),'panorama')
    def test_configs(self):
        for p in n.PROFILES:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                for file,content in n.graphic.client_overrides(p).items():
                    path=root/file.removeprefix('client-overrides/')
                    path.parent.mkdir(parents=True,exist_ok=True)
                    path.write_text(content)
                n.check_configs(root,p)

if __name__=='__main__':unittest.main()
