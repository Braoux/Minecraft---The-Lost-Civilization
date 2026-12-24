# #546 — Windows launcher offline contract

Exact reviewed source baseline #614
`8cb0d1c670cc02d95af3d6c2bd34ec3872ec3640`.
No change to the actual locked PowerShell sources:

| Source | SHA256 |
| --- | --- |
| Demarrer.ps1 | 76eeb36d92edd5495f375ac0bdd5ec1b61dfe4af03ff98545ed5b3ea4058add4 |
| Arreter.ps1 | 3e414c72e63d2182c8fcc582f07ae1c20be3a10b281b61453bc90252ae3804f7 |
| Transport.ps1 | a5575d12870969cef48270811fdd89b0a3c270957ad525766ebeb8728238b470 |

Concrete BAT defect: #614 wrappers invoked the PowerShell child then
`pause` without explicitly propagating its result. The narrow replacement
captures %ERRORLEVEL% immediately and returns it after pause, preserving
the existing double-click UX and quoted package directory. New exact
SHA256: DEMARRER.bat
`e68f27b9267c4e6b2b19d6273e9b9e592211683186e72955617fa3386286bfdf`;
ARRETER.bat
`03887bf5ce30dca76d7ad20dbcd0131524eb6854bf7c8e294fd2ab649294e6cc`.
The narrow .gitattributes lines preserve these exact LF bytes across
Windows checkouts. Future source/packaging pin changes require review;
the previously frozen #614 locked ZIP is not silently rewritten.

## Tests

Run on a disposable Windows host using both interpreters:

    powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File tests/unified-windows-launcher/Verify.ps1 -ExpectedMajor 5
    pwsh -NoProfile -NonInteractive -ExecutionPolicy Bypass -File tests/unified-windows-launcher/Verify.ps1 -ExpectedMajor 7

The ExecutionPolicy option is only for this test process; no persisted
policy/daemon settings are changed. The workflow uses hosted windows-2022,
read-only checkout pinned by commit, neither Docker service nor port
publication, and no credentials, real usernames or launch activation.

- Parse the exact three production PowerShell ASTs, require no errors,
  and check local-activation guard appears before Docker discovery.
- Execute exact locked scripts in a private path containing spaces.
  Docker discovery and both Docker command spellings are mocked to fail
  and leave a sentinel; child PATH excludes Docker. Require fixed
  refusal exit 2, no readiness indication, no session/report creation,
  and zero observed Docker discovery/command calls. Transport receives
  deliberately invalid fixture IDs, not real infrastructure.
- Execute the exact AST-extracted Start-Child quoting routine against a
  pure local PowerShell echo script (space-containing path/argument,
  trailing backslash, rejected embedded quote). No package process
  or Docker invocation.
- Execute exact AST-extracted Exclusive and file-inventory/release-lock
  code against synthetic files only. Valid exact inventory, invalid lock,
  duplicate/path traversal, corrupted and extra source files. Containing
  directory deliberately includes spaces, source-relative roster remains
  exact and canonical.
- Execute exact Save-Report function with a pure stub for its single
  expected `docker cp` argument vector; writes one synthetic JSON,
  refuses second publication and verifies no overwrite.
- Invoke the actual BAT wrappers with synthetic PowerShell children
  returning 37. Redirected stdin avoids the pause prompt and asserts
  both exact wrapper exit codes are preserved.

Only fixed evidence markers or parser error code/line are exposed, not raw
logs or identities. These are local synthetic tests, **not** Docker Desktop,
Prism, native authentication, networking, actual release/activation or gameplay
qualification. If PowerShell parsing reveals a new defect, correct the
specific source after review and regenerate exact package source pins.

Preparation host has no PowerShell interpreter. This lot contains the
repo-ready workflow and source-only tests; the Windows 5.1/7 executions
remain pending until the workflow is run on a hosted Windows executor.
No GitHub write, Docker execution or user action performed.
