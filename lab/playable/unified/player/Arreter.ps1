$ErrorActionPreference = 'Stop'
$Container = 'tlc-lab-unifie-010-player'
$owner = docker inspect --format '{{index .Config.Labels "org.tlc.lab"}}' $Container
if ($LASTEXITCODE -ne 0 -or $owner -ne 'tlc-unified-player-010') {
    Write-Host 'Aucun serveur actif reconnu; rien ne sera arrete.'
    exit 1
}
docker stop --time 90 $Container
exit $LASTEXITCODE
