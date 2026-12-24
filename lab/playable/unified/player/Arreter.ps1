$ErrorActionPreference = 'Stop'
$Container = 'tlc-lab-unifie-010-player'
$containerJson = docker container inspect $Container
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Aucun serveur actif reconnu; rien ne sera arrete.'
    exit 1
}
$containerInfo = @(($containerJson -join "`n") | ConvertFrom-Json)[0]
if ($containerInfo.Config.Labels.'org.tlc.lab' -ne 'tlc-unified-player-010') {
    Write-Host 'Aucun serveur actif reconnu; rien ne sera arrete.'
    exit 1
}
docker stop --time 90 $Container
exit $LASTEXITCODE
