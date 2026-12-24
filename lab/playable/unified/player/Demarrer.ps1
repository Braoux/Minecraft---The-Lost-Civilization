$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$Image = 'tlc-lab-unifie:0.1.0-prequalification'
$Volume = 'tlc-lab-unifie-010-prequalification'
$Container = 'tlc-lab-unifie-010-player'
$Label = 'tlc-unified-player-010'
function Check([string]$stage) {
    if ($LASTEXITCODE -ne 0) { throw "$stage (code Docker $LASTEXITCODE)" }
}
function Save-Report {
    $out = Join-Path $PSScriptRoot 'rapports'
    New-Item -ItemType Directory -Force -Path $out | Out-Null
    $dest = Join-Path $out ("session-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + ".json")
    docker cp "${Container}:/data/session-report.json" "$dest"
    if ($LASTEXITCODE -eq 0) { Write-Host "Rapport : $dest" -ForegroundColor Green }
    else { Write-Warning 'Pas de rapport final : le serveur n a pas termine proprement ou n a pas demarre.' }
}
try {
    Get-Command docker -ErrorAction Stop | Out-Null
    docker info --format '{{.OSType}}'
    Check 'Docker Desktop doit etre demarre en mode Linux'
    Write-Host 'TLC - Laboratoire unifie 0.1.0 (prequalification)'
    Write-Host '10 stations installees sur 19. Pas de modification des autres laboratoires.'
    Write-Host 'EULA serveur Minecraft : https://aka.ms/MinecraftEULA'
    $answer = Read-Host 'Avez-vous lu et acceptez-vous cette EULA ? (oui/non)'
    if ($answer.Trim().ToLowerInvariant() -ne 'oui') { throw 'EULA non acceptee. Rien ne sera lance.' }
    $inputNames = Read-Host 'Pseudos Minecraft Java (1 a 4, separes par des virgules; Entree = braucks)'
    if ([string]::IsNullOrWhiteSpace($inputNames)) { $inputNames = 'braucks' }
    $names = @($inputNames.Split(',') | ForEach-Object { $_.Trim() })
    if ($names.Count -lt 1 -or $names.Count -gt 4 -or @($names | Where-Object { $_ -notmatch '^[A-Za-z0-9_]{3,16}$' }).Count -ne 0 -or @($names | Sort-Object -Unique).Count -ne $names.Count) {
        throw 'Pseudos Minecraft invalides ou dupliques.'
    }
    # Never stop or remove an unrelated container. A previously interrupted
    # owned container is preserved if it is still running.
    $existing = docker ps -a --filter "name=^/${Container}$" --format '{{.Names}}'
    Check 'Inventaire des conteneurs'
    if ($existing -eq $Container) {
        $containerJson = docker container inspect $Container
        Check 'Verification du conteneur'
        $containerInfo = @(($containerJson -join "`n") | ConvertFrom-Json)[0]
        if ($containerInfo.Config.Labels.'org.tlc.lab' -ne $Label) { throw 'Conteneur du meme nom non reconnu. Aucune suppression.' }
        if ($containerInfo.State.Running -eq $true) { throw 'Le serveur du laboratoire est deja lance. Utilisez ARRETER.bat pour le fermer proprement.' }
        Save-Report
        docker rm $Container | Out-Host
        Check 'Nettoyage du conteneur termine'
    }
    Write-Host 'Preparation : telechargement des versions verrouillees, compilation du generateur. Patientez.'
    docker build --tag $Image .
    Check 'Construction du serveur'
    docker volume create --label "org.tlc.lab=$Label" $Volume | Out-Host
    Check 'Volume de carte'
    $volumeJson = docker volume inspect $Volume
    Check 'Verification du volume'
    $volumeInfo = @(($volumeJson -join "`n") | ConvertFrom-Json)[0]
    if ($volumeInfo.Labels.'org.tlc.lab' -ne $Label) { throw 'Volume non reconnu. Aucune modification.' }
    docker run --rm --network none --mount "type=volume,source=$Volume,target=/data" -e TLC_EULA=accepted $Image seed
    Check 'Generation de la carte'
    Write-Host 'Demarrage du serveur. Laissez cette fenetre ouverte.'
    Write-Host 'Pour finir : tapez stop dans la console, puis Entree (ou ARRETER.bat).'
    docker run -it --name $Container --label "org.tlc.lab=$Label" --log-opt max-size=20m --log-opt max-file=2 -p '127.0.0.1:25565:25565' --mount "type=volume,source=$Volume,target=/data" -e TLC_EULA=accepted -e "TLC_PLAYERS=$($names -join ',')" $Image play
    $serverExit = $LASTEXITCODE
    Save-Report
    if ($serverExit -ne 0) { throw "Serveur interrompu (code $serverExit). Conservez le diagnostic." }
    docker rm $Container | Out-Host
    Check 'Nettoyage du conteneur termine'
    Write-Host 'Session terminee. Carte conservee.'
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
