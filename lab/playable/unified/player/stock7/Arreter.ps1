# Native replacement candidate for #589; requests stop of the exact owned session.
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$LocalEnabled=$false
try {
    if (-not $LocalEnabled) {throw 'TLC_LAB_REFUSED'}
    if ($env:OS -cne 'Windows_NT' -or $env:DOCKER_HOST -or $env:DOCKER_CONTEXT) {throw 'TLC_LAB_REFUSED'}
    $path=Join-Path $PSScriptRoot 'stock7-active-session.json'
    $s=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    if ($s.volume -cne 'tlc-unified-stock7-target-trial' -or $s.sessionId -cnotmatch '^[a-f0-9]{32}$' -or $s.container -cnotmatch '^[a-f0-9]{64}$' -or $s.network -cnotmatch '^[a-f0-9]{64}$' -or $s.context -cnotmatch '^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$') {throw 'TLC_LAB_REFUSED'}
    if ($s.release_lock_sha256 -cnotmatch '^[a-f0-9]{64}$' -or $s.image -cnotmatch '^sha256:[a-f0-9]{64}$' -or
        (Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'release-lock.json') -Algorithm SHA256).Hash.ToLowerInvariant() -cne $s.release_lock_sha256) {throw 'TLC_LAB_REFUSED'}
    $docker=(Get-Command docker.exe -CommandType Application -ErrorAction Stop).Source
    $endpoint=(& $docker --context $s.context context inspect --format '{{.Endpoints.docker.Host}}' $s.context 2>$null | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $endpoint -cnotmatch '^npipe:////\./pipe/(dockerDesktopLinuxEngine|docker_engine)$') {throw 'TLC_LAB_REFUSED'}
    $raw=& $docker --context $s.context container inspect $s.container 2>$null
    if ($LASTEXITCODE -ne 0) {throw 'TLC_LAB_REFUSED'}
    $c=@(($raw -join "`n") | ConvertFrom-Json)[0]
    if ($c.Id -cne $s.container -or $c.Image -cne $s.image -or $c.Config.Labels.'org.tlc.release.lock' -cne $s.release_lock_sha256 -or $c.Config.Labels.'org.tlc.lab' -cne 'tlc-unified-stock7-target-trial-v1' -or $c.Config.Labels.'org.tlc.transport.session' -cne $s.sessionId -or $c.State.Running -ne $true) {throw 'TLC_LAB_REFUSED'}
    if (@($c.Mounts).Count -ne 1 -or $c.Mounts[0].Type -cne 'volume' -or $c.Mounts[0].Name -cne 'tlc-unified-stock7-target-trial' -or $c.Mounts[0].Destination -cne '/data') {throw 'TLC_LAB_REFUSED'}
    $signal=Join-Path $PSScriptRoot ("owner-stop-"+$s.sessionId+".signal")
    if (-not (Test-Path -LiteralPath $signal)) {
        $f=[IO.File]::Open($signal,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try {$b=[Text.Encoding]::ASCII.GetBytes("stop`n");$f.Write($b,0,$b.Length);$f.Flush($true)} finally {$f.Dispose()}
    }
    Write-Host 'Arret demande au superviseur. Attendez le rapport dans la fenetre de demarrage.'
} catch {
    Write-Host 'Aucune session native reconnue; aucun conteneur arrete.' -ForegroundColor Red
    exit 2
}
