# Stock7 target trial ONLY. Locked pending exact independent owner qualification and approval.
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$LocalEnabled=$false
$ApprovedReleaseSha=''
$Volume='tlc-unified-stock7-target-trial'
$Label='tlc-unified-stock7-target-trial-v1'
$ImageName='tlc-unified-stock7-target-trial'
$Active=Join-Path $PSScriptRoot 'stock7-active-session.json'
$Owner=$null;$Relay=$null;$ContainerId=$null;$NetworkId=$null
function Need([bool]$ok) { if (-not $ok) { throw 'TLC_LAB_REFUSED' } }
function D([string[]]$argsList) {
    $out=& $script:DockerExe --context $script:Context @argsList 2>$null
    Need ($LASTEXITCODE -eq 0)
    return ($out -join "`n")
}
function J([string[]]$a) { return (D $a | ConvertFrom-Json) }
function Hash([string]$path) { return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Exclusive([string]$path,[string]$body) {
    $f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try {$bytes=[Text.UTF8Encoding]::new($false).GetBytes($body);$f.Write($bytes,0,$bytes.Length);$f.Flush($true)} finally {$f.Dispose()}
}
function Start-Child([string]$exe,[string[]]$a) {
    $si=New-Object Diagnostics.ProcessStartInfo
    $si.FileName=$exe
    $si.Arguments=($a | ForEach-Object {
        Need ($_ -notmatch '["\r\n]');'"'+($_ -replace '(\\+)$','$1$1')+'"'
    }) -join ' '
    $si.UseShellExecute=$false;$si.CreateNoWindow=$true
    $si.RedirectStandardInput=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
    $p=New-Object Diagnostics.Process;$p.StartInfo=$si;Need ($p.Start())
    $discard=$p.StandardError.ReadToEndAsync()
    return $p
}
function Need-Bounded-Log($Log) {
    Need ($null -ne $Log -and $null -ne $Log.Config)
    $keys=@($Log.Config.PSObject.Properties.Name)
    Need ($null -ne $Log -and $Log.Type -is [string] -and $Log.Type -ceq 'json-file' -and $keys.Count -eq 2 -and @($keys | Where-Object { $_ -cnotin @('max-size','max-file') }).Count -eq 0 -and $Log.Config.'max-size' -is [string] -and $Log.Config.'max-size' -ceq '1m' -and $Log.Config.'max-file' -is [string] -and $Log.Config.'max-file' -ceq '1')
}
function Owned-Container {
    $c=@(J @('container','inspect',$ContainerId))[0]
    Need ($c.Id -ceq $ContainerId -and $c.Image -ceq $Image -and $c.Config.Labels.'org.tlc.release.lock' -ceq $ApprovedReleaseSha -and $c.Config.Labels.'org.tlc.lab' -ceq $Label -and $c.Config.Labels.'org.tlc.transport.session' -ceq $SessionId)
    Need (@($c.Mounts).Count -eq 1 -and $c.Mounts[0].Type -ceq 'volume' -and $c.Mounts[0].Name -ceq $Volume -and $c.Mounts[0].Destination -ceq '/data')
    Need-Bounded-Log $c.HostConfig.LogConfig
    return $c
}
function Owned-Network([bool]$empty) {
    $n=@(J @('network','inspect',$NetworkId))[0]
    Need ($n.Id -ceq $NetworkId -and $n.Name -ceq ('tlc-stock7-net-'+$SessionId) -and $n.Labels.'org.tlc.transport.session' -ceq $SessionId)
    Need ($n.Driver -ceq 'bridge' -and $n.Scope -ceq 'local' -and $n.EnableIPv4 -eq $true -and $n.EnableIPv6 -eq $false -and $n.Internal -eq $false)
    Need ($n.Options.'com.docker.network.bridge.enable_icc' -ceq 'false' -and $n.Options.'com.docker.network.bridge.gateway_mode_ipv4' -ceq 'nat' -and $n.Options.'com.docker.network.bridge.host_binding_ipv4' -ceq '127.0.0.1' -and $n.Options.'com.docker.network.bridge.enable_ip_masquerade' -ceq 'true')
    if ($empty) {Need (@($n.Containers.PSObject.Properties.Name).Count -eq 0 -or $null -eq $n.Containers)}
    return $n
}
function Verify-TransportClosed {
    # Verify the exact owned container again, then inspect only its bounded
    # native namespace socket tables. The Windows Docker publication can
    # remain listening while the internal relay is absent: never use host
    # port presence/absence as evidence of internal closure.
    $owned=Owned-Container
    Need ($owned.State.Running -eq $true)
    $check='/opt/tlc/source/lab/playable/unified/player/stock7/transport_closed.py'
    $deadline=(Get-Date).AddSeconds(10)
    do {
        $raw=& $script:DockerExe --context $script:Context exec --user '10000:10000' $ContainerId python3 -B $check 2>$null
        if ($LASTEXITCODE -eq 0 -and ($raw -join "`n") -ceq 'TLC_STOCK7_TRANSPORT_CLOSED') {return}
        Start-Sleep -Milliseconds 250
    } while ((Get-Date) -lt $deadline)
    throw 'TLC_STOCK7_TRANSPORT_NOT_CONFIRMED'
}
function Save-Report {
    $out=Join-Path $PSScriptRoot 'rapports'
    New-Item -ItemType Directory -Force -Path $out | Out-Null
    Need ((Test-Path -LiteralPath $out -PathType Container) -and ((Get-Item -LiteralPath $out -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
    $leaf='tlc-session-'+$Session+'.json';$dest=Join-Path $out $leaf
    Need (-not (Test-Path -LiteralPath $dest))
    $temp=Join-Path $out ('.pending-'+$SessionId)
    Need (-not (Test-Path -LiteralPath $temp));New-Item -ItemType Directory -Path $temp | Out-Null
    $candidate=Join-Path $temp $leaf
    D @('cp',"${ContainerId}:/data/native-session-reports/$leaf",$candidate) | Out-Null
    Need ((Get-Item -LiteralPath $candidate).Length -le 2MB -and ((Get-Item -LiteralPath $candidate -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
    $report=Get-Content -LiteralPath $candidate -Raw | ConvertFrom-Json
    Need ($report.schema -eq 1 -and $report.session -ceq $Session -and $report.profile_sha256 -ceq $release.profile_sha256 -and $report.release_ready -eq $false -and
          $report.scope -cin @('supplied_session_observations_not_release_qualification','native_session_report_unavailable'))
    [IO.File]::Move($candidate,$dest) # no overwrite
    Remove-Item -LiteralPath $temp
    Write-Host "Rapport : $dest" -ForegroundColor Green
}
try {
    Need ($LocalEnabled -and $ApprovedReleaseSha -cmatch '^[a-f0-9]{64}$')
    Need ($env:OS -ceq 'Windows_NT' -and [string]::IsNullOrEmpty($env:DOCKER_HOST) -and [string]::IsNullOrEmpty($env:DOCKER_CONTEXT))
    Need (-not (Test-Path -LiteralPath $Active))
    $script:DockerExe=(Get-Command docker.exe -CommandType Application -ErrorAction Stop).Source
    $script:Context=(& $script:DockerExe context show 2>$null | Out-String).Trim();Need ($LASTEXITCODE -eq 0 -and $script:Context -cmatch '^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$')
    $endpoint=D @('context','inspect','--format','{{.Endpoints.docker.Host}}',$script:Context)
    Need ($endpoint -cmatch '^npipe:////\./pipe/(dockerDesktopLinuxEngine|docker_engine)$')
    Need ((D @('info','--format','{{.OSType}}')) -ceq 'linux')
    $version=D @('version','--format','{{.Server.Version}}');Need ($version -match '^\d+\.\d+\.\d+$' -and [version]$version -ge [version]'28.0.0')
    $releasePath=Join-Path $PSScriptRoot 'release-lock.json';Need ((Hash $releasePath) -ceq $ApprovedReleaseSha)
    $release=Get-Content -LiteralPath $releasePath -Raw | ConvertFrom-Json
    Need ($release.package_variant -ceq 'stock7_target_trial_candidate' -and $release.package_state -ceq 'bounded_player_trial' -and
          $release.trial_authorized -eq $true -and $release.player_release -eq $false -and $release.export_schema -eq 7 -and
          $release.native_host_classes -eq 52 -and $release.stations_stocked -eq 12 -and $release.sable_bodies -eq 4 -and
          $release.owner_volume -ceq $Volume -and $release.owner_label -ceq $Label -and $release.image_name -ceq $ImageName -and
          $release.host_port -eq 25579 -and $release.host_jar_sha256 -cmatch '^[a-f0-9]{64}$' -and
          $release.build_receipt_sha256 -cmatch '^[a-f0-9]{64}$' -and $release.provenance_sha256 -cmatch '^[a-f0-9]{64}$')
    Need ((Hash (Join-Path $PSScriptRoot 'provenance.json')) -ceq $release.provenance_sha256)
    Need ((Hash (Join-Path $PSScriptRoot 'tlc-unified-player-host.jar')) -ceq $release.host_jar_sha256)
    Need ((Hash (Join-Path $PSScriptRoot 'build-receipt.json')) -ceq $release.build_receipt_sha256)
    Need ($release.dockerignore_sha256 -cmatch '^[a-f0-9]{64}$' -and (Hash (Join-Path $PSScriptRoot '.dockerignore')) -ceq $release.dockerignore_sha256)
    $ImageTag=$ImageName+':'+$ApprovedReleaseSha
    Need ($release.schema -eq 1 -and $release.proof_sha256 -cmatch '^[a-f0-9]{64}$' -and $release.seed_sha256 -cmatch '^[a-f0-9]{64}$' -and $release.profile_sha256 -cmatch '^[a-f0-9]{64}$')
    Need ((Hash (Join-Path $PSScriptRoot 'seed.tar.gz')) -ceq $release.seed_sha256)
    Need ((Hash (Join-Path $PSScriptRoot 'proof.json')) -ceq $release.proof_sha256)
    Need ((Hash (Join-Path $PSScriptRoot 'TLC-Lab-Unifie.mrpack')) -ceq $release.profile_sha256)
    $Transport=Join-Path $PSScriptRoot 'Transport.ps1';Need ((Hash $Transport) -ceq $release.transport_sha256)
    # First launch builds locally from the reviewed exact source inventory.
    # No prebuilt third-party binaries, arbitrary Dockerfile or mutable tag.
    $manifestPath=Join-Path $PSScriptRoot 'native-source-pins.sha256'
    Need ($release.source_manifest_sha256 -cmatch '^[a-f0-9]{64}$' -and (Hash $manifestPath) -ceq $release.source_manifest_sha256)
    $pinned=@{}
    foreach ($row in (Get-Content -LiteralPath $manifestPath)) {
        Need ($row -cmatch '^([a-f0-9]{64})  (source/[A-Za-z0-9_./+\-]+|Dockerfile\.native|Transport\.ps1)$')
        $expectedHash=$Matches[1];$rel=$Matches[2]
        Need (-not $pinned.ContainsKey($rel) -and @($rel.Split('/') | Where-Object {$_ -in @('','.','..') -or $_.EndsWith('.')}).Count -eq 0)
        $pinned[$rel]=$expectedHash
        $file=Join-Path $PSScriptRoot $rel
        Need ((Test-Path -LiteralPath $file -PathType Leaf) -and ((Get-Item -LiteralPath $file -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0 -and (Hash $file) -ceq $expectedHash)
    }
    $actual=@('Dockerfile.native','Transport.ps1')
    $sourceRoot=Join-Path $PSScriptRoot 'source'
    Need ((Test-Path -LiteralPath $sourceRoot -PathType Container) -and ((Get-Item -LiteralPath $sourceRoot -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
    foreach ($entry in (Get-ChildItem -LiteralPath $sourceRoot -Recurse -Force)) {
        Need (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
        if (-not $entry.PSIsContainer) {$actual+=('source/'+$entry.FullName.Substring($sourceRoot.Length+1).Replace('\','/'))}
    }
    Need ($actual.Count -eq $pinned.Count -and @($actual | Where-Object {-not $pinned.ContainsKey($_)}).Count -eq 0)
    # Port collision is a refusal, never stop other software or old labs.
    $existingListeners=@(Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object {$_.LocalPort -eq 25579})
    Need ($existingListeners.Count -eq 0)
    $imageReceiptPath=Join-Path $PSScriptRoot 'stock7-owner-image.json'
    if (-not (Test-Path -LiteralPath $imageReceiptPath)) {
        # Never replace an unrelated or previously unreceipted image tag.
        $existingTags=@((D @('image','ls','--format','{{.Repository}}:{{.Tag}}')).Split("`n"))
        Need ($ImageTag -cnotin $existingTags)
        $buildId=[Guid]::NewGuid().ToString('N');$iid=Join-Path $PSScriptRoot ('.stock7-image-'+$buildId+'.iid')
        $buildLog=Join-Path $PSScriptRoot ('native-build-'+$buildId+'.log')
        Write-Host 'Premiere preparation : compilation et telechargements verifies. Patientez.'
        & $script:DockerExe --context $script:Context build --file (Join-Path $PSScriptRoot 'Dockerfile.native') --label "org.tlc.release.lock=$ApprovedReleaseSha" --label "org.tlc.lab=$Label" --tag $ImageTag --iidfile $iid $PSScriptRoot *> $buildLog
        Need ($LASTEXITCODE -eq 0)
        $built=(Get-Content -LiteralPath $iid -Raw).Trim();Need ($built -cmatch '^sha256:[a-f0-9]{64}$')
        Exclusive $imageReceiptPath ((@{release_lock_sha256=$ApprovedReleaseSha;image_id=$built;image_tag=$ImageTag} | ConvertTo-Json -Compress)+"`n")
    }
    $imageReceipt=Get-Content -LiteralPath $imageReceiptPath -Raw | ConvertFrom-Json
    Need ($imageReceipt.release_lock_sha256 -ceq $ApprovedReleaseSha -and $imageReceipt.image_tag -ceq $ImageTag -and $imageReceipt.image_id -cmatch '^sha256:[a-f0-9]{64}$')
    $Image=$imageReceipt.image_id;$imageInfo=@(J @('image','inspect',$Image))[0]
    Need ($imageInfo.Id -ceq $Image -and $imageInfo.Config.Labels.'org.tlc.release.lock' -ceq $ApprovedReleaseSha -and $imageInfo.Config.Labels.'org.tlc.lab' -ceq $Label -and $ImageTag -cin @($imageInfo.RepoTags))
    Write-Host 'TLC - Essai isole schema7, train habitable et sol 64 RPM. Grand dirigeable stocke, pas de pilotage.'
    Write-Host 'EULA serveur Minecraft acceptee pour ce projet (mandat TLC).'
    $inputNames=Read-Host 'Pseudos Minecraft Java autorises (1 a 4, separes par des virgules)'
    $names=@($inputNames.Split(',') | ForEach-Object {$_.Trim()})
    Need ($names.Count -ge 1 -and $names.Count -le 4 -and @($names | Where-Object {$_ -notmatch '^[A-Za-z0-9_]{3,16}$'}).Count -eq 0 -and @($names | Sort-Object -Unique).Count -eq $names.Count)
    # No default username or account lookup. No hosted CI uses these names.
    $volumes=@((D @('volume','ls','--format','{{.Name}}')).Split("`n"))
    if ($Volume -notin $volumes) {
        Need ((D @('volume','create','--label',"org.tlc.lab=$Label",'--label',"org.tlc.release.lock=$ApprovedReleaseSha",$Volume)) -ceq $Volume)
    }
    $v=@(J @('volume','inspect',$Volume))[0]
    Need ($v.Name -ceq $Volume -and $v.Driver -ceq 'local' -and $v.Labels.'org.tlc.lab' -ceq $Label -and $v.Labels.'org.tlc.release.lock' -ceq $ApprovedReleaseSha)
    Need ($null -eq $v.Options -or @($v.Options.PSObject.Properties.Name).Count -eq 0)
    Need ([string]::IsNullOrWhiteSpace((D @('ps','-a','--filter',"volume=$Volume",'--format','{{.ID}}'))))
    $Session=[Guid]::NewGuid().ToString('D');$SessionId=$Session.Replace('-','')
    $NetworkId=D @('network','create','--driver','bridge','--ipv4=true','--ipv6=false','--opt','com.docker.network.bridge.enable_icc=false','--opt','com.docker.network.bridge.gateway_mode_ipv4=nat','--opt','com.docker.network.bridge.host_binding_ipv4=127.0.0.1','--opt','com.docker.network.bridge.enable_ip_masquerade=true','--label',"org.tlc.transport.session=$SessionId",("tlc-stock7-net-"+$SessionId))
    Need ($NetworkId -cmatch '^[a-f0-9]{64}$');Owned-Network $true | Out-Null
    # Transport mapping only; Java itself binds loopback inside the container.
    $ContainerId=D @('create','--pull=never','--network',$NetworkId,'--label',"org.tlc.lab=$Label",'--label',"org.tlc.transport.session=$SessionId",'--publish','127.0.0.1:25579:25566/tcp','--user','10000:10000','--cap-drop','ALL','--security-opt','no-new-privileges','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,size=64m','--memory','6g','--pids-limit','256','--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1','--interactive','--mount',"type=volume,source=$Volume,target=/data",'--env','TLC_EULA=accepted','--env',"TLC_PLAYERS=$($names -join ',')",'--env',"TLC_SESSION_UUID=$Session",'--entrypoint','python3',$Image,'-B','/opt/tlc/source/lab/playable/unified/player/stock7/stock7_owner_entrypoint.py')
    Need ($ContainerId -cmatch '^[a-f0-9]{64}$');Owned-Container | Out-Null
    Exclusive $Active ((@{session=$Session;sessionId=$SessionId;container=$ContainerId;network=$NetworkId;context=$script:Context;volume=$Volume;release_lock_sha256=$ApprovedReleaseSha;image=$Image} | ConvertTo-Json -Compress)+"`n")
    $StopPath=Join-Path $PSScriptRoot ("owner-stop-"+$SessionId+".signal")
    $RelayStop=Join-Path (Split-Path -Parent $Transport) ("transport-stop-"+$SessionId+".signal")
    Need (-not (Test-Path -LiteralPath $StopPath) -and -not (Test-Path -LiteralPath $RelayStop))
    $Owner=Start-Child $script:DockerExe @('--context',$script:Context,'start','-ai',$ContainerId)
    $ownerLine=$Owner.StandardOutput.ReadLineAsync();$relayLine=$null;$relayReady=$false;$relayStopped=$false;$relayExitSettled=$false;$stop=$false;$stopSent=$false;$reportSeen=$false;$availableStations=0
    $started=Get-Date;$relayAt=$null;$stopAt=$null
    Write-Host 'Demarrage natif. Attendez la confirmation avant de rejoindre.'
    while (-not $Owner.HasExited -or $null -ne $ownerLine -or ($null -ne $Relay -and -not $Relay.HasExited)) {
        if (Test-Path -LiteralPath $StopPath -PathType Leaf) {$stop=$true}
        if ($null -ne $ownerLine -and $ownerLine.IsCompleted) {
            $line=$ownerLine.Result
            if ($null -eq $line) {$ownerLine=$null} else {
                $ownerLine=$Owner.StandardOutput.ReadLineAsync()
                if ($line -cmatch '^TLC_LOCAL_OWNER_READY stations=([12])$' -and $null -eq $Relay -and -not $stop) {
                    $availableStations=[int]$Matches[1]
                    $Relay=Start-Child (Join-Path $PSHOME 'powershell.exe') @('-NoProfile','-NonInteractive','-File',$Transport,'-ContainerId',$ContainerId,'-NetworkId',$NetworkId,'-SessionId',$SessionId)
                    $relayLine=$Relay.StandardOutput.ReadLineAsync();$relayAt=Get-Date
                } elseif ($line -ceq 'TLC_LOCAL_OWNER_REFUSED') {$stop=$true}
                elseif ($line -cmatch '^TLC_LOCAL_OWNER_REPORT session=([0-9a-f-]{36}) clean_stop=([01])$') {
                    Need ($Matches[1] -ceq $Session -and -not $reportSeen);$reportSeen=$true;$cleanStop=$Matches[2] -ceq '1'
                }
            }
        }
        if ($null -ne $relayLine -and $relayLine.IsCompleted) {
            $line=$relayLine.Result
            if ($null -eq $line) {$relayLine=$null} else {
                $relayLine=$Relay.StandardOutput.ReadLineAsync()
                if ($line -ceq 'TLC_TRANSPORT_READY' -and -not $relayReady -and -not $stop) {
                    $relayReady=$true;Write-Host 'Connectez-vous avec votre instance Prism unique : 127.0.0.1:25579' -ForegroundColor Green
                    if ($availableStations -eq 1) {Write-Host 'Atelier Create accessible; wagon en attente de qualification.'} else {Write-Host 'Atelier Create et wagon accessibles.'}
                    Write-Host 'Essai cible : train habitable et sol 64. Grand dirigeable stocke seulement; conduite non qualifiee.'
                    Write-Host 'Pour terminer, lancez ARRETER.bat (ne fermez pas cette fenetre).'
                } elseif ($line -ceq 'TLC_TRANSPORT_STOPPED') {$relayStopped=$true}
                elseif ($line -ceq 'TLC_TRANSPORT_REFUSED') {$stop=$true}
            }
        }
        if ($Owner.HasExited -or ($null -ne $Relay -and $Relay.HasExited -and -not $relayStopped)) {$stop=$true}
        if (-not $relayReady -and ((Get-Date)-$started).TotalSeconds -gt 300) {$stop=$true}
        if ($stop -and $null -ne $Relay -and -not $Relay.HasExited -and -not (Test-Path -LiteralPath $RelayStop)) {Exclusive $RelayStop "stop`n";$stopAt=Get-Date}
        if ($null -ne $stopAt -and $null -ne $Relay -and -not $Relay.HasExited -and ((Get-Date)-$stopAt).TotalSeconds -gt 25) {
            # Kill only the owned relay watchdog; its independent 12s lease expires.
            $Relay.Kill();$Relay.WaitForExit();Start-Sleep -Seconds 13
        }
        if ($null -ne $Relay -and $Relay.HasExited -and -not $relayExitSettled) {if (-not $relayStopped) {Start-Sleep -Seconds 13};$relayExitSettled=$true}
        if ($stop -and -not $stopSent -and -not $Owner.HasExited -and ($null -eq $Relay -or $relayExitSettled)) {
            Verify-TransportClosed
            $Owner.StandardInput.WriteLine('TLC_OWNER_STOP');$Owner.StandardInput.Flush();$stopSent=$true
        }
        Start-Sleep -Milliseconds 100
    }
    $Owner.WaitForExit()
    $c=Owned-Container;Need (-not $c.State.Running)
    if ($reportSeen) {Save-Report}
    else {throw 'Rapport absent : conteneur et carte conserves pour diagnostic.'}
    # Preserve the report even for interrupted session. No volume deletion.
    D @('rm',$ContainerId) | Out-Null;Owned-Network $true | Out-Null;D @('network','rm',$NetworkId) | Out-Null
    $activeRecord=Get-Content -LiteralPath $Active -Raw | ConvertFrom-Json
    Need ($activeRecord.session -ceq $Session -and $activeRecord.container -ceq $ContainerId -and $activeRecord.network -ceq $NetworkId -and $activeRecord.volume -ceq $Volume -and $activeRecord.release_lock_sha256 -ceq $ApprovedReleaseSha -and $activeRecord.image -ceq $Image)
    Remove-Item -LiteralPath $Active
    if ($Owner.ExitCode -ne 0 -or -not $cleanStop) {throw 'Session interrompue; rapport conserve, sauvegarde non qualifiee.'}
    Write-Host 'Session terminee, carte conservee.'
} catch {
    # Never stop unrelated containers. On controller error request only own
    # relay stop then own owner stop; preserve active state/logs for diagnosis.
    if ($null -ne $Relay -and -not $Relay.HasExited) {try {if (-not (Test-Path -LiteralPath $RelayStop)) {Exclusive $RelayStop "stop`n"};if (-not $Relay.WaitForExit(25000)) {$Relay.Kill();$Relay.WaitForExit();Start-Sleep -Seconds 13}} catch {}}
    if ($null -ne $Relay -and -not $relayStopped) {Start-Sleep -Seconds 13}
    if ($null -ne $Owner -and -not $Owner.HasExited) {
        try {
            if (-not $stopSent) {
                $closedVerified=$false
                try {Verify-TransportClosed;$closedVerified=$true} catch {}
                if ($closedVerified) {
                    $Owner.StandardInput.WriteLine('TLC_OWNER_STOP');$Owner.StandardInput.Flush();$stopSent=$true
                } else {
                    # EOF is emergency, never normal STOP. The owner revokes
                    # authority and retains its lock on unverified closure.
                    $Owner.StandardInput.Close()
                }
            }
            $Owner.WaitForExit(100000) | Out-Null
        } catch {try {$Owner.StandardInput.Close()} catch {}}
    }
    Write-Host 'TLC : lancement ou session non qualifie. Carte et diagnostics conserves.' -ForegroundColor Red
    exit 2
} finally {
    if ($null -ne $Relay) {$Relay.Dispose()}
    if ($null -ne $Owner) {$Owner.Dispose()}
}
