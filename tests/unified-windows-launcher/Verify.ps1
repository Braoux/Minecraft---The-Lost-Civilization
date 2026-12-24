# Pure Windows PowerShell AST + local synthetic fixture tests. No Docker/network.
param([Parameter(Mandatory=$true)][ValidateSet(5,7)][int]$ExpectedMajor)
$ErrorActionPreference='Stop'
function Check-Test([bool]$ok,[string]$gate) { if (-not $ok) { throw ('TLC_WINDOWS_OFFLINE_REFUSED '+$gate) } }
Check-Test ($env:OS -ceq 'Windows_NT' -and $PSVersionTable.PSVersion.Major -eq $ExpectedMajor) 'shell_version'
$Repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Player=Join-Path $Repo 'lab/playable/unified/player'
$Transport=Join-Path $Repo 'lab/playable/unified/native/player/transport/Transport.ps1'
$HostExe=[Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
$Root=Join-Path ([IO.Path]::GetTempPath()) ('TLC offline spaces '+[Guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($Root) | Out-Null
function Content([string]$path,[string]$text) { [IO.File]::WriteAllText($path,$text,[Text.UTF8Encoding]::new($false)) }
function Digest([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Parse([string]$path) {
    $tokens=$null;$errors=$null
    $ast=[System.Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
    if (@($errors).Count -ne 0) {
        # Only parser code/line, no raw source, paths or private content.
        foreach ($e in $errors) {Write-Host ('TLC_WINDOWS_PARSE_REFUSED id='+$e.ErrorId+' line='+$e.Extent.StartLineNumber)}
        throw 'TLC_WINDOWS_OFFLINE_REFUSED parse'
    }
    return $ast
}
function FunctionText($ast,[string]$name) {
    $found=@($ast.FindAll({param($a) $a -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq $name},$true))
    Check-Test ($found.Count -eq 1) 'function_ast'
    return $found[0].Extent.Text
}
function Child([string]$exe,[string]$arguments) {
    $si=New-Object Diagnostics.ProcessStartInfo
    $si.FileName=$exe;$si.Arguments=$arguments;$si.UseShellExecute=$false;$si.CreateNoWindow=$true
    $si.RedirectStandardInput=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
    # Deliberately omit Docker/system tool search from synthetic children.
    $si.EnvironmentVariables['PATH']=(Join-Path $env:SystemRoot 'System32')+';'+(Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0')+';'+$PSHOME
    $si.EnvironmentVariables['DOCKER_HOST']='';$si.EnvironmentVariables['DOCKER_CONTEXT']=''
    $p=New-Object Diagnostics.Process;$p.StartInfo=$si
    try {
        Check-Test ($p.Start()) 'child_start';$p.StandardInput.Close()
        $out=$p.StandardOutput.ReadToEndAsync();$err=$p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit(30000)) {$p.Kill();$p.WaitForExit();throw 'TLC_WINDOWS_OFFLINE_REFUSED child_timeout'}
        return [PSCustomObject]@{Code=$p.ExitCode;Out=$out.Result;Err=$err.Result}
    } finally {$p.Dispose()}
}
function Quote([string]$x) {Check-Test ($x -notmatch '["\r\n]') 'quote';return '"'+($x -replace '(\\+)$','$1$1')+'"'}
function RunPS([string]$script,[string[]]$a=@()) {
    $all=@('-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',$script)+$a
    return Child $HostExe (($all | ForEach-Object {Quote $_}) -join ' ')
}
try {
    $startFile=Join-Path $Player 'Demarrer.ps1';$stopFile=Join-Path $Player 'Arreter.ps1'
    Check-Test ((Digest $startFile) -ceq '4d968ee2eab715f5a3b39eaced213332ca0d103c516adc59ca0d2f9a93ccb62e') 'start_exact_pin'
    Check-Test ((Digest $stopFile) -ceq '3e414c72e63d2182c8fcc582f07ae1c20be3a10b281b61453bc90252ae3804f7') 'stop_exact_pin'
    Check-Test ((Digest $Transport) -ceq 'f51887dac30df528e8a50fac433c4e91954954da8005df4f265c77db145025ee') 'transport_exact_pin'
    Check-Test ((Digest (Join-Path $Player 'DEMARRER.bat')) -ceq 'e68f27b9267c4e6b2b19d6273e9b9e592211683186e72955617fa3386286bfdf') 'start_batch_pin'
    Check-Test ((Digest (Join-Path $Player 'ARRETER.bat')) -ceq '03887bf5ce30dca76d7ad20dbcd0131524eb6854bf7c8e294fd2ab649294e6cc') 'stop_batch_pin'
    $start=Parse $startFile;$stop=Parse $stopFile;$relay=Parse $Transport
    $startText=$start.Extent.Text;$stopText=$stop.Extent.Text;$relayText=$relay.Extent.Text
    Check-Test ($startText.Contains('$LocalEnabled=$false') -and $startText.Contains("$"+'ApprovedReleaseSha='+"''")) 'start_locked'
    Check-Test ($stopText.Contains('$LocalEnabled=$false')) 'stop_locked'
    Check-Test ($startText.IndexOf('Need ($LocalEnabled -and') -lt $startText.IndexOf('Get-Command docker.exe') -and $startText.IndexOf('Need ($LocalEnabled -and') -ge 0) 'start_guard_order'
    Check-Test ($stopText.IndexOf('if (-not $LocalEnabled)') -lt $stopText.IndexOf('Get-Command docker.exe') -and $stopText.IndexOf('if (-not $LocalEnabled)') -ge 0) 'stop_guard_order'
    Check-Test ($relayText.Contains('TLC_TRANSPORT_REFUSED') -and $relayText.Contains('127.0.0.1') -and $relayText.Contains('25566/tcp')) 'relay_contract'
    Check-Test ($startText.Contains('max-size=1m') -and $startText.Contains('max-file=1') -and $startText.Contains('json-file') -and $startText.Contains('Need-Bounded-Log $c.HostConfig.LogConfig')) 'start_bounded_logger'
    Check-Test ($relayText.Contains('HostConfig.LogConfig') -and $relayText.Contains('Need-Bounded-Log $c.LogConfig')) 'transport_bounded_logger'
    Write-Host ('TLC_WINDOWS_AST_PASS shell='+$ExpectedMajor+' scripts=3')
    # Execute only each exact pure LogConfig guard, never a Docker command.
    foreach ($ast in @($start,$relay)) {
        . ([ScriptBlock]::Create((FunctionText $ast 'Need')+"`n"+(FunctionText $ast 'Need-Bounded-Log')))
        $goodLog=ConvertFrom-Json '{"Type":"json-file","Config":{"max-size":"1m","max-file":"1"}}'
        Need-Bounded-Log $goodLog
        foreach ($raw in @(
            '{"Type":"local","Config":{"max-size":"1m","max-file":"1"}}',
            '{"Type":"json-file","Config":{}}',
            '{"Type":"json-file","Config":{"max-size":"-1","max-file":"1"}}',
            '{"Type":"json-file","Config":{"max-size":"1m","max-file":1}}',
            '{"Type":"json-file","Config":{"MAX-SIZE":"1m","max-file":"1"}}',
            '{"Type":"json-file","Config":{"max-size":"1m","max-file":"1","env":"PRIVATE"}}'
        )) {
            $rejected=$false
            try {Need-Bounded-Log (ConvertFrom-Json $raw)} catch {$rejected=$true}
            Check-Test $rejected 'logger_rejection'
        }
    }
    Write-Host 'TLC_WINDOWS_BOUNDED_LOG_PASS helpers=2 refused=12 runtime=0'

    # Execute exact locked scripts in a path with spaces. Mock command
    # discovery as well as both docker spellings; any attempt leaves a
    # sentinel and throws before a real executable can be reached.
    $lockDir=Join-Path $Root 'locked launcher';[IO.Directory]::CreateDirectory($lockDir)|Out-Null
    Copy-Item -LiteralPath $startFile,$stopFile,$Transport -Destination $lockDir
    $sentinel=Join-Path $lockDir 'DOCKER-COMMAND-TOUCHED'
    $wrapper=Join-Path $lockDir 'Guard wrapper.ps1'
    Content $wrapper @'
param([string]$Target,[string]$Sentinel,[switch]$Transport)
$global:TlcSentinel=$Sentinel
function global:RefuseDocker { [IO.File]::WriteAllText($global:TlcSentinel,'unexpected Docker discovery');throw 'OFFLINE_DOCKER_REFUSED' }
function global:Get-Command { if ($args -contains 'docker.exe' -or $args -contains 'docker') {RefuseDocker}; Microsoft.PowerShell.Core\Get-Command @args }
function global:docker.exe { RefuseDocker }
function global:docker { RefuseDocker }
if ($Transport) {& $Target -ContainerId 'invalid-fixture' -NetworkId 'invalid-fixture' -SessionId 'invalid-fixture'}
else {& $Target}
exit $LASTEXITCODE
'@
    foreach ($n in ('Demarrer.ps1','Arreter.ps1','Transport.ps1')) {
        $argsList=@('-Target',(Join-Path $lockDir $n),'-Sentinel',$sentinel)
        if ($n -ceq 'Transport.ps1') {$argsList+= '-Transport'}
        $result=RunPS $wrapper $argsList
        Check-Test ($result.Code -eq 2 -and -not (Test-Path -LiteralPath $sentinel)) 'locked_refusal'
        Check-Test (-not $result.Out.Contains('TLC_TRANSPORT_READY') -and -not $result.Out.Contains('Connectez-vous')) 'no_ready'
    }
    Check-Test (-not (Test-Path -LiteralPath (Join-Path $lockDir 'native-active-session.json')) -and -not (Test-Path -LiteralPath (Join-Path $lockDir 'rapports'))) 'no_side_effect'
    Write-Host 'TLC_WINDOWS_LOCKED_REFUSAL_PASS scripts=3 docker_calls=0'
    # Invoke exact Start-Child function with a pure PowerShell echo child;
    # no Docker, credentials, actual username or executable from the package.
    . ([ScriptBlock]::Create((FunctionText $start 'Need')+"`n"+(FunctionText $start 'Start-Child')))
    $echoScript=Join-Path $Root 'echo fixture.ps1'
    Content $echoScript 'ConvertTo-Json -InputObject @($args) -Compress'
    $fixtureArgs=@('alpha beta','C:\path with spaces\','synthetic_value')
    $p=Start-Child $HostExe (@('-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',$echoScript)+$fixtureArgs)
    try {
        $p.StandardInput.Close();$out=$p.StandardOutput.ReadToEndAsync()
        if (-not $p.WaitForExit(30000)) {$p.Kill();throw 'TLC_WINDOWS_OFFLINE_REFUSED quote_timeout'}
        $decoded=ConvertFrom-Json -InputObject $out.Result;$values=@($decoded)
        if ($p.ExitCode -ne 0 -or $values.Count -ne $fixtureArgs.Count) {throw 'TLC_WINDOWS_OFFLINE_REFUSED quote_count'}
        for ($i=0;$i -lt $values.Count;$i++) {if ($values[$i] -cne $fixtureArgs[$i]) {throw 'TLC_WINDOWS_OFFLINE_REFUSED quote_value'}}
    } finally {$p.Dispose()}
    $rejected=$false;try {Start-Child $HostExe @('bad"quote') | Out-Null} catch {$rejected=$true}
    if (-not $rejected) {throw 'TLC_WINDOWS_OFFLINE_REFUSED quote_rejection'}
    # Test the exact Exclusive function; keep independent test assertions.
    . ([ScriptBlock]::Create((FunctionText $start 'Exclusive')))
    $existing=Join-Path $Root 'existing report.json';Exclusive $existing 'first'
    $rejected=$false;try {Exclusive $existing 'second'} catch {$rejected=$true}
    if (-not $rejected -or [IO.File]::ReadAllText($existing) -cne 'first') {throw 'TLC_WINDOWS_OFFLINE_REFUSED exclusive'}
    Write-Host 'TLC_WINDOWS_QUOTING_EXCLUSIVE_PASS child=1 overwrite=0'
    # Reuse actual release-lock + source-inventory statements by AST range.
    # This fixture executes only the exact file/hash validation block.
    $tryAst=@($start.FindAll({param($a) $a -is [System.Management.Automation.Language.TryStatementAst] -and $a.Body.Extent.Text.Contains('Need ($LocalEnabled -and')},$true))
    if ($tryAst.Count -ne 1) {throw 'TLC_WINDOWS_OFFLINE_REFUSED manifest_ast'}
    $statements=$tryAst[0].Body.Statements;$startIndex=-1;$endIndex=-1
    for ($i=0;$i -lt $statements.Count;$i++) {
        $text=$statements[$i].Extent.Text.Trim()
        if ($text.StartsWith('$releasePath=')) {$startIndex=$i}
        if ($text.StartsWith('Need ($actual.Count -eq $pinned.Count')) {$endIndex=$i}
    }
    if ($startIndex -lt 0 -or $endIndex -lt $startIndex) {throw 'TLC_WINDOWS_OFFLINE_REFUSED manifest_range'}
    $manifestCode=($statements[$startIndex..$endIndex] | ForEach-Object {$_.Extent.Text}) -join "`n"
    if ($manifestCode.Contains('DockerExe') -or $manifestCode.Contains('Read-Host')) {throw 'TLC_WINDOWS_OFFLINE_REFUSED manifest_scope'}
    $fixture=Join-Path $Root 'package inventory spaces'
    # Real package inventory disallows spaces in source member names;
    # containing directory may have spaces. Start from exact allowed path.
    [IO.Directory]::CreateDirectory((Join-Path $fixture 'source/sub'))|Out-Null
    foreach ($n in ('seed.tar.gz','proof.json','TLC-Lab-Unifie.mrpack','Dockerfile.native','Transport.ps1','source/sub/file.py')) {Content (Join-Path $fixture $n) ('synthetic '+$n)}
    $manifestPath=Join-Path $fixture 'native-source-pins.sha256';$releasePath=Join-Path $fixture 'release-lock.json'
    $rows=(@('Dockerfile.native','Transport.ps1','source/sub/file.py') | ForEach-Object {(Digest (Join-Path $fixture $_))+'  '+$_}) -join "`n"
    function RunManifest([string]$rows,[bool]$valid,[bool]$wrongLock=$false) {
        Content $manifestPath ($rows+"`n")
        $release=@{schema=1;proof_sha256=(Digest (Join-Path $fixture 'proof.json'));seed_sha256=(Digest (Join-Path $fixture 'seed.tar.gz'));profile_sha256=(Digest (Join-Path $fixture 'TLC-Lab-Unifie.mrpack'));transport_sha256=(Digest (Join-Path $fixture 'Transport.ps1'));source_manifest_sha256=(Digest $manifestPath)}
        Content $releasePath ($release | ConvertTo-Json -Compress)
        $approved=Digest $releasePath;if ($wrongLock) {$approved='0'*64}
        $runner=Join-Path $fixture 'manifest pure runner.ps1'
        $code=(FunctionText $start 'Need')+"`n"+(FunctionText $start 'Hash')+"`n"+'$ErrorActionPreference="Stop"'+"`n"+'$ApprovedReleaseSha="'+$approved+'"'+"`ntry {"+ "`n"+$manifestCode+"`n"+'exit 0 } catch {exit 2}'
        Content $runner $code
        $result=RunPS $runner
        if (($valid -and $result.Code -ne 0) -or (-not $valid -and $result.Code -ne 2)) {throw 'TLC_WINDOWS_OFFLINE_REFUSED manifest_result'}
    }
    RunManifest $rows $true
    RunManifest $rows $false $true
    RunManifest ($rows+"`n"+($rows.Split("`n")[0])) $false
    RunManifest ($rows+"`n"+('0'*64)+'  source/../escape') $false
    Content (Join-Path $fixture 'source/sub/file.py') 'mutated';RunManifest $rows $false
    Content (Join-Path $fixture 'source/sub/file.py') 'synthetic source/sub/file.py'
    Content (Join-Path $fixture 'source/extra.py') 'extra';RunManifest $rows $false
    Remove-Item -LiteralPath (Join-Path $fixture 'source/extra.py');RunManifest $rows $true
    Write-Host 'TLC_WINDOWS_PACKAGE_INVENTORY_PASS fixtures=7'
    # Run actual Save-Report extracted function with pure stub D (no Docker).
    $reportDir=Join-Path $Root 'report fixture spaces';[IO.Directory]::CreateDirectory($reportDir)|Out-Null
    $runner=Join-Path $reportDir 'report pure runner.ps1'
    $reportCode=(FunctionText $start 'Need')+"`n"+(FunctionText $start 'Save-Report')+"`n"+@'
$ErrorActionPreference='Stop'
$Session='11111111-1111-4111-8111-111111111111'
$SessionId=$Session.Replace('-','')
$ContainerId='a'*64
$release=[PSCustomObject]@{profile_sha256='b'*64}
$script:Calls=0
function D([string[]]$a) {
    $script:Calls++
    if ($a.Count -ne 3 -or $a[0] -cne 'cp' -or $a[1] -cne ($ContainerId+':/data/native-session-reports/tlc-session-'+$Session+'.json')) {throw 'fixture_scope'}
    $report=@{session=$Session;profile_sha256=$release.profile_sha256;release_ready=$false}|ConvertTo-Json -Compress
    [IO.File]::WriteAllText($a[2],$report,[Text.UTF8Encoding]::new($false))
}
try {
    Save-Report
    $dest=Join-Path $PSScriptRoot ('rapports/tlc-session-'+$Session+'.json')
    $before=(Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash
    $rejected=$false;try {Save-Report} catch {$rejected=$true}
    if (-not $rejected -or $script:Calls -ne 1 -or (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash -cne $before) {exit 2}
    exit 0
} catch {exit 2}
'@
    Content $runner $reportCode
    $result=RunPS $runner
    if ($result.Code -ne 0) {throw 'TLC_WINDOWS_OFFLINE_REFUSED report_copy'}
    Write-Host 'TLC_WINDOWS_REPORT_COPY_PASS exclusive=1 synthetic=1'
    # Exact BAT wrapper, synthetic child exit 37; redirected stdin prevents pause
    # from waiting. No live launcher, no Docker, no account.
    $batDir=Join-Path $Root 'batch fixture spaces';[IO.Directory]::CreateDirectory($batDir)|Out-Null
    foreach ($pair in @(@('DEMARRER.bat','Demarrer.ps1'),@('ARRETER.bat','Arreter.ps1'))) {
        $bat=Join-Path $batDir $pair[0];Copy-Item -LiteralPath (Join-Path $Player $pair[0]) -Destination $bat
        Content (Join-Path $batDir $pair[1]) 'exit 37'
        $result=Child $env:ComSpec ('/d /s /c ""'+$bat+'" < NUL"')
        if ($result.Code -ne 37) {throw 'TLC_WINDOWS_OFFLINE_REFUSED batch_exit'}
    }
    Write-Host 'TLC_WINDOWS_BATCH_EXIT_PASS wrappers=2 exit=37'
    Write-Host ('TLC_WINDOWS_OFFLINE_PASS shell='+$ExpectedMajor+' runtime=0 docker=0 network=0')
} finally {
    # Delete only this invocation's private synthetic directory.
    Remove-Item -LiteralPath $Root -Recurse -Force
}
