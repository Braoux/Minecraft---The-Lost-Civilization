"""Conservative compile decision; never skip the required workflow/job."""
import pathlib,re,subprocess,sys,os,unittest,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
def runner_only(path):
    if re.fullmatch(r"tests/gametest-harness/[^/]+\.md",path):return True
    if re.fullmatch(r"tests/gametest-harness/[^/]+\.sh",path):return True
    if re.fullmatch(r"tests/gametest-harness/(parse_[^/]+\.py|test_parse_[^/]+\.py|check_[^/]+_abi\.py)",path):return True
    return bool(re.fullmatch(r"lab/playable/candidates/(ground289|naval294)/[^/]+\.md",path))
def needs_compile(paths):
    # Unknown, empty, new config or mixed paths all choose full compile.
    return not paths or not all(runner_only(p) for p in paths)
def decision():
    if os.environ.get("GITHUB_EVENT_NAME")!="pull_request":return True
    try:
        # checkout's exact PR merge commit must have two parents. Diff actual tree
        # and --no-renames so source->doc renames still include the source path.
        parents=subprocess.check_output(["git","rev-list","--parents","-n1","HEAD"],cwd=ROOT,text=True).split()
        if len(parents)!=3 or parents[0]!=os.environ.get("GITHUB_SHA"):return True
        raw=subprocess.check_output(["git","diff","--name-only","--no-renames","-z",parents[1],parents[0]],cwd=ROOT)
        paths=[p.decode("utf-8","strict") for p in raw.split(b"\0") if p]
        return needs_compile(paths)
    except (OSError,ValueError,subprocess.SubprocessError):return True
class Filters(unittest.TestCase):
    def test_java(self):self.assertTrue(needs_compile(["tests/gametest-harness/src/naval294Probe/java/fr/tlc/lab/A.java"]))
    def test_source_outside(self):
        for p in ("lab/playable/candidates/ground289/Ground289ReferenceTests.java","runtime/expedition-core/src/main/java/A.java"):
            self.assertTrue(needs_compile([p]))
    def test_exact_fixtures(self):
        for p in ("lab/playable/candidates/ground289/ground289_diagnostic_pad.nbt","lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json"):
            self.assertTrue(needs_compile([p]))
    def test_build_inputs(self):
        for p in ("tests/gametest-harness/build.gradle","tests/gametest-harness/generate_fixture.py","tests/gametest-harness/settings.gradle","tests/gametest-harness/stage_core_mods.py"):
            self.assertTrue(needs_compile([p]))
    def test_runner_and_oracle(self):
        for p in ("tests/gametest-harness/run-naval294-oneshot.sh","tests/gametest-harness/parse_ground289_result.py","tests/gametest-harness/test_parse_naval294_result.py","tests/gametest-harness/check_ground289_contact_abi.py"):
            self.assertFalse(needs_compile([p]))
    def test_doc_only(self):
        for p in ("tests/gametest-harness/GROUND289-CONTACT.md","lab/playable/candidates/naval294/NAVAL-294.md"):
            self.assertFalse(needs_compile([p]))
    def test_unknown_stays_main(self):self.assertTrue(needs_compile(["tests/gametest-harness/new-config.xml"]))
    def test_own_workflow(self):self.assertTrue(needs_compile([".github/workflows/tlc-gametest-harness.yml"]))
    def test_mixed_and_rename(self):
        self.assertTrue(needs_compile(["tests/gametest-harness/run-naval294-oneshot.sh","tests/gametest-harness/src/main/java/X.java"]))
    def test_empty_fails_safe(self):self.assertTrue(needs_compile([]))
    def test_nested_script_not_allowed(self):self.assertTrue(needs_compile(["tests/gametest-harness/src/main/resources/a.sh"]))
    def test_bad_shell_propagates(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'bad.sh';p.write_text('if then\n')
            q=subprocess.run(['bash','-c','for f in "$1"/*.sh; do bash -n "$f" || exit 1; done','check',t],capture_output=True)
            self.assertNotEqual(q.returncode,0)
if __name__=="__main__":
    if sys.argv[1:]==["--plan"]:
        full=decision()
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:f.write("compile="+str(full).lower()+"\n")
        print("Full Gradle compilation required." if full else "Runner-only change: offline checks, required job remains active.")
    else:unittest.main()
