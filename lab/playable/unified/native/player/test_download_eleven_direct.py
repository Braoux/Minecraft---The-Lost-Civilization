"""Offline-only exact branch/downloader isolation tests; no HTTP or real token."""
import io,os,tempfile,unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import download_eleven_direct as d
import native_waiting_direct as host

class DirectArtifactTest(unittest.TestCase):
    def env(self,branch):
        return {'GITHUB_ACTIONS':'true','GITHUB_REPOSITORY':'Braoux/Minecraft---The-Lost-Civilization',
                'GITHUB_ACTOR':'Braoux','GITHUB_TRIGGERING_ACTOR':'Braoux','GITHUB_RUN_ATTEMPT':'1',
                'RUNNER_ENVIRONMENT':'github-hosted','GITHUB_EVENT_NAME':'push','GITHUB_REF':branch,
                'TLC_ACTIONS_READ_TOKEN':'synthetic-test-not-a-real-token'}
    def test_exact_copy_only_one_branch_constant(self):
        root=Path(__file__).resolve().parent
        original=(root/'download_eleven.py').read_bytes()
        direct=(root/'download_eleven_direct.py').read_bytes()
        old=b'refs/heads/ci/546-unified-eleven-native-waiting-once-20261224'
        self.assertEqual(original.count(old),1)
        self.assertEqual(direct,original.replace(old,d.BRANCH.encode('ascii')))
        self.assertEqual(d.BRANCH,host.BRANCH)
    def test_wrong_branches_refuse_before_token_or_http(self):
        for branch in ('refs/heads/main',
                       'refs/heads/ci/546-unified-eleven-native-waiting-once-20261224',
                       'refs/heads/ci/546-unified-eleven-direct-waiting-once-20261224',
                       'refs/heads/ci/546-unified-eleven-direct-waiting-artifact-once-20261224-extra'):
            with self.subTest(branch=branch),patch.dict(os.environ,self.env(branch),clear=True),patch.object(d,'download') as get,patch.object(d,'write_exact') as put:
                with self.assertRaisesRegex(d.Refused,'owned_runner'):d.main(Path('/fiction/artifact'))
                get.assert_not_called();put.assert_not_called()
    def test_exact_branch_consumes_only_scoped_token_and_fixed_receipt(self):
        with patch.dict(os.environ,self.env(d.BRANCH),clear=True),patch.object(d,'download',return_value=b'fixture') as get,patch.object(d,'write_exact') as put,redirect_stdout(io.StringIO()) as sink:
            d.main(Path('/fiction/artifact'))
            get.assert_called_once_with('synthetic-test-not-a-real-token')
            put.assert_called_once_with(Path('/fiction/artifact'),b'fixture')
            self.assertNotIn('TLC_ACTIONS_READ_TOKEN',os.environ)
            self.assertEqual(sink.getvalue(),'TLC_NATIVE_WAITING_EXACT_ELEVEN_ARTIFACT_READ\n')
            self.assertNotIn('synthetic-test-not-a-real-token',sink.getvalue())
    def test_non_owned_event_refuses_even_exact_branch(self):
        env=self.env(d.BRANCH);env['GITHUB_ACTOR']='Other'
        with patch.dict(os.environ,env,clear=True),patch.object(d,'download') as get:
            with self.assertRaisesRegex(d.Refused,'owned_runner'):d.main(Path('/fiction/artifact'))
            get.assert_not_called()
if __name__=='__main__':unittest.main()
