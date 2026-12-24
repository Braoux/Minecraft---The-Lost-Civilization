# Stock7 private target trial watchdog. Source locked: owner authority is reobserved before every lease.
param(
    [Parameter(Mandatory=$true)][string]$ContainerId,
    [Parameter(Mandatory=$true)][string]$NetworkId,
    [Parameter(Mandatory=$true)][string]$SessionId
)
$ErrorActionPreference = 'Stop'
$TransportEnabled=$false
$AuthorityPath='/opt/tlc/source/lab/playable/unified/player/stock7/transport_authority.py'
$ExpectedMapping = @{'HostIp'='127.0.0.1'; 'HostPort'='25579'}
$RelayPath = '/opt/tlc/source/lab/playable/unified/player/transport/relay.py'
$Proc = $null
$Started = $false
function Need([bool]$Condition) {
    if (-not $Condition) { throw 'TLC_TRANSPORT_REFUSED' }
}
function Docker([string[]]$A) {
    $out = & $script:DockerExe --context $script:Context @A 2>$null
    Need ($LASTEXITCODE -eq 0)
    return ($out -join "`n")
}
function Json([string[]]$A) {
    return (Docker $A | ConvertFrom-Json)
}
function Same-Keys($Obj, [string[]]$Keys) {
    return ($null -ne $Obj -and @($Obj.PSObject.Properties.Name).Count -eq $Keys.Count -and @($Keys | Where-Object { $_ -notin $Obj.PSObject.Properties.Name }).Count -eq 0)
}
function Private-IPv4([string]$Address) {
    if ($Address -notmatch '^(10\.(\d{1,3}\.){2}\d{1,3}|172\.(1[6-9]|2[0-9]|3[01])\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})$') { return $false }
    $ip = $null
    return ([System.Net.IPAddress]::TryParse($Address,[ref]$ip) -and $ip.AddressFamily -eq [System.Net.Sockets.AddressFamily]::InterNetwork -and $ip.ToString() -ceq $Address)
}
function Need-Bounded-Log($Log) {
    Need ($null -ne $Log -and $null -ne $Log.Config)
    $keys=@($Log.Config.PSObject.Properties.Name)
    Need ($null -ne $Log -and $Log.Type -is [string] -and $Log.Type -ceq 'json-file' -and $keys.Count -eq 2 -and @($keys | Where-Object { $_ -cnotin @('max-size','max-file') }).Count -eq 0 -and $Log.Config.'max-size' -is [string] -and $Log.Config.'max-size' -ceq '1m' -and $Log.Config.'max-file' -is [string] -and $Log.Config.'max-file' -ceq '1')
}
function Mapping($Ports) {
    Need (Same-Keys $Ports @('25566/tcp'))
    $p = @($Ports.'25566/tcp')
    Need ($p.Count -eq 1 -and $p[0].HostIp -ceq $ExpectedMapping.HostIp -and $p[0].HostPort -ceq $ExpectedMapping.HostPort)
}
function Hash([string]$Path) {return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()}
function Active-Authority {
    # Never infer authority from a Docker container supplied on the command
    # line. The exact local launcher's exclusive record, reviewed release,
    # image, session and context must still agree at every renewal.
    Need $TransportEnabled
    $statePath=Join-Path $PSScriptRoot 'stock7-active-session.json'
    $releasePath=Join-Path $PSScriptRoot 'release-lock.json'
    foreach ($path in @($statePath,$releasePath)) {
        Need (Test-Path -LiteralPath $path -PathType Leaf)
        $item=Get-Item -LiteralPath $path -Force
        Need ($item.Length -gt 0 -and $item.Length -le 16384 -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
    }
    $a=Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    $release=Get-Content -LiteralPath $releasePath -Raw | ConvertFrom-Json
    Need (Same-Keys $a @('session','sessionId','container','network','context','volume','release_lock_sha256','image'))
    $uuid=[Guid]::Empty
    Need ($a.session -is [string] -and [Guid]::TryParseExact($a.session,'D',[ref]$uuid) -and $uuid.ToString('D') -ceq $a.session -and $uuid.ToString('N') -ceq $SessionId)
    Need ($a.sessionId -ceq $SessionId -and $a.container -ceq $ContainerId -and $a.network -ceq $NetworkId -and
          $a.context -ceq $script:Context -and $a.volume -ceq 'tlc-unified-stock7-target-trial' -and
          $a.release_lock_sha256 -cmatch '^[a-f0-9]{64}$' -and $a.image -cmatch '^sha256:[a-f0-9]{64}$' -and
          (Hash $releasePath) -ceq $a.release_lock_sha256)
    Need ($release.schema -eq 1 -and $release.package_variant -ceq 'stock7_target_trial_candidate' -and
          $release.package_state -ceq 'bounded_player_trial' -and $release.export_schema -eq 7 -and
          $release.trial_authorized -eq $true -and $release.player_release -eq $false -and
          $release.owner_volume -ceq $a.volume -and $release.owner_label -ceq 'tlc-unified-stock7-target-trial-v1' -and
          $release.host_port -eq 25579 -and $release.transport_sha256 -cmatch '^[a-f0-9]{64}$' -and
          (Hash $PSCommandPath) -ceq $release.transport_sha256)
    return $a
}
function Gate {
    # Never use a remote Docker context/host; no raw inspect env or logs.
    Need ([string]::IsNullOrEmpty($env:DOCKER_HOST) -and [string]::IsNullOrEmpty($env:DOCKER_CONTEXT))
    $endpoint = Docker @('context','inspect','--format','{{.Endpoints.docker.Host}}',$script:Context)
    Need ($endpoint -cmatch '^npipe:////\./pipe/(dockerDesktopLinuxEngine|docker_engine)$')
    Need ((Docker @('info','--format','{{.OSType}}')) -ceq 'linux')
    $version = Docker @('version','--format','{{.Server.Version}}')
    Need ($version -match '^\d+\.\d+\.\d+$')
    Need ([version]$version -ge [version]'28.0.0')
    $active=Active-Authority
    $n = Json @('network','inspect','--format','{{json .}}',$NetworkId)
    Need ($n.Id -ceq $NetworkId -and $n.Name -ceq ('tlc-stock7-net-'+$SessionId) -and $n.Driver -ceq 'bridge' -and $n.Scope -ceq 'local')
    Need ($n.EnableIPv4 -eq $true -and $n.EnableIPv6 -eq $false -and $n.Internal -eq $false -and $n.Ingress -eq $false)
    Need ($n.Labels.'org.tlc.transport.session' -ceq $SessionId)
    Need ($n.Options.'com.docker.network.bridge.enable_icc' -ceq 'false' -and $n.Options.'com.docker.network.bridge.gateway_mode_ipv4' -ceq 'nat' -and $n.Options.'com.docker.network.bridge.host_binding_ipv4' -ceq '127.0.0.1')
    Need ($n.Options.'com.docker.network.bridge.enable_ip_masquerade' -ceq 'true' -and [string]::IsNullOrEmpty($n.Options.'com.docker.network.bridge.trusted_host_interfaces'))
    Need (Same-Keys $n.Containers @($ContainerId))
    # One bounded field projection, not full inspect (no env, credentials or command line).
    $fields='{"Id":{{json .Id}},"Image":{{json .Image}},"Running":{{json .State.Running}},"ReadonlyRootfs":{{json .HostConfig.ReadonlyRootfs}},"Tmpfs":{{json .HostConfig.Tmpfs}},"Labels":{{json .Config.Labels}},"Privileged":{{json .HostConfig.Privileged}},"PublishAllPorts":{{json .HostConfig.PublishAllPorts}},"Mode":{{json .HostConfig.NetworkMode}},"User":{{json .Config.User}},"CapDrop":{{json .HostConfig.CapDrop}},"CapAdd":{{json .HostConfig.CapAdd}},"SecurityOpt":{{json .HostConfig.SecurityOpt}},"Devices":{{json .HostConfig.Devices}},"PidMode":{{json .HostConfig.PidMode}},"Mounts":{{json .Mounts}},"Bindings":{{json .HostConfig.PortBindings}},"LogConfig":{{json .HostConfig.LogConfig}},"Ports":{{json .NetworkSettings.Ports}},"Networks":{{json .NetworkSettings.Networks}}}'
    $c = Json @('inspect','--type','container','--format',$fields,$ContainerId)
    Need ($c.Id -ceq $ContainerId -and $c.Image -ceq $active.image -and $c.Running -eq $true -and
          $c.Labels.'org.tlc.release.lock' -ceq $active.release_lock_sha256 -and
          $c.Labels.'org.tlc.transport.session' -ceq $SessionId -and $c.Labels.'org.tlc.lab' -ceq 'tlc-unified-stock7-target-trial-v1')
    Need ($c.ReadonlyRootfs -eq $true -and (Same-Keys $c.Tmpfs @('/tmp')) -and $c.Tmpfs.'/tmp' -ceq 'rw,noexec,nosuid,size=64m')
    Need ($c.Privileged -eq $false -and $c.PublishAllPorts -eq $false -and $c.Mode -cin @($NetworkId,$n.Name) -and $c.User -ceq '10000:10000')
    Need (@($c.CapDrop).Count -eq 1 -and @($c.CapDrop)[0] -ceq 'ALL')
    Need ($null -eq $c.CapAdd -or @($c.CapAdd).Count -eq 0)
    Need (@($c.SecurityOpt).Count -eq 1 -and @($c.SecurityOpt)[0] -cin @('no-new-privileges','no-new-privileges=true'))
    Need (($null -eq $c.Devices -or @($c.Devices).Count -eq 0) -and [string]::IsNullOrEmpty($c.PidMode))
    Need (@($c.Mounts).Count -eq 1 -and $c.Mounts[0].Type -ceq 'volume' -and $c.Mounts[0].Name -ceq 'tlc-unified-stock7-target-trial' -and $c.Mounts[0].Destination -ceq '/data' -and $c.Mounts[0].RW -eq $true)
    Need-Bounded-Log $c.LogConfig
    Mapping $c.Bindings
    Mapping $c.Ports
    $nets=$c.Networks
    Need (Same-Keys $nets @($n.Name))
    $ep = $nets.($n.Name); $entry = $n.Containers.$ContainerId
    Need ($ep.NetworkID -ceq $NetworkId -and -not [string]::IsNullOrEmpty($ep.EndpointID) -and $entry.EndpointID -ceq $ep.EndpointID -and $entry.IPv4Address -ceq ($ep.IPAddress+'/'+$ep.IPPrefixLen))
    Need ((Private-IPv4 $ep.IPAddress) -and (Private-IPv4 $ep.Gateway) -and $ep.IPAddress -cne $ep.Gateway)
    Need ([string]::IsNullOrEmpty($ep.GlobalIPv6Address) -and [string]::IsNullOrEmpty($entry.IPv6Address))
    Need (@($n.IPAM.Config).Count -eq 1 -and $n.IPAM.Config[0].Gateway -ceq $ep.Gateway)
    # Independently inspect Windows host listen addresses. Absence or NAT
    # behavior the checker cannot verify is refusal, not an inferred pass.
    $listen = @(Get-NetTCPConnection -State Listen -LocalPort 25579 -ErrorAction Stop)
    Need ($listen.Count -ge 1 -and @($listen | Where-Object { $_.LocalAddress -cne '127.0.0.1' }).Count -eq 0)
    # Exact owner PID/Java child/READY marker/listener authority; no prior
    # whitelist assumption and no host-generated authorization marker.
    Need ((Docker @('exec','--user','10000:10000',$ContainerId,'python3','-B',$AuthorityPath,'--session',$SessionId)) -ceq 'TLC_STOCK7_TRANSPORT_AUTHORIZED')
    return [PSCustomObject]@{IP=$ep.IPAddress; Gateway=$ep.Gateway}
}
try {
    Need ($TransportEnabled -and $env:OS -ceq 'Windows_NT')
    Need ($ContainerId -cmatch '^[a-f0-9]{64}$' -and $NetworkId -cmatch '^[a-f0-9]{64}$' -and $SessionId -cmatch '^[a-f0-9]{32}$')
    $script:DockerExe=(Get-Command docker.exe -CommandType Application -ErrorAction Stop).Source
    Need ([string]::IsNullOrEmpty($env:DOCKER_HOST) -and [string]::IsNullOrEmpty($env:DOCKER_CONTEXT))
    $script:Context=(& $script:DockerExe context show 2>$null | Out-String).Trim()
    Need ($LASTEXITCODE -eq 0 -and $script:Context -cmatch '^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$')
    # A fresh session ID owns one stop request; never remove an old marker.
    $StopPath=Join-Path $PSScriptRoot ("transport-stop-"+$SessionId+".signal")
    Need (-not (Test-Path -LiteralPath $StopPath))
    $gate=Gate
    $si=New-Object System.Diagnostics.ProcessStartInfo
    $si.FileName=$script:DockerExe
    # All interpolated values are already exact lowercase IDs or canonical IPv4.
    $si.Arguments="--context $script:Context exec -i --user 10000:10000 $ContainerId python3 -B $RelayPath --expected-ip $($gate.IP) --gateway $($gate.Gateway)"
    $si.UseShellExecute=$false; $si.CreateNoWindow=$true
    $si.RedirectStandardInput=$true; $si.RedirectStandardOutput=$true; $si.RedirectStandardError=$true
    $Proc=New-Object System.Diagnostics.Process
    $Proc.StartInfo=$si
    $Started=$Proc.Start()
    Need $Started
    # No raw stderr or Docker inspect included in user-facing progress or report.
    $discard=$Proc.StandardError.ReadToEndAsync()
    $Proc.StandardInput.WriteLine('TLC_RENEW');$Proc.StandardInput.Flush()
    $line=$Proc.StandardOutput.ReadLineAsync()
    Need ($line.Wait(5000) -and $line.Result -ceq 'TLC_TRANSPORT_READY' -and -not $Proc.HasExited)
    Write-Output 'TLC_TRANSPORT_READY'
    # Any topology change, controller death or missed validation revokes lease.
    while (-not $Proc.HasExited) {
        Start-Sleep -Seconds 2
        if (Test-Path -LiteralPath $StopPath -PathType Leaf) {
            $Proc.StandardInput.WriteLine('TLC_STOP');$Proc.StandardInput.Flush()
            Need ($Proc.WaitForExit(5000) -and $Proc.ExitCode -eq 0)
            Write-Output 'TLC_TRANSPORT_STOPPED'
            exit 0
        }
        $again=Gate
        Need ($again.IP -ceq $gate.IP -and $again.Gateway -ceq $gate.Gateway -and -not $Proc.HasExited)
        $Proc.StandardInput.WriteLine('TLC_RENEW');$Proc.StandardInput.Flush()
    }
    throw 'TLC_TRANSPORT_REFUSED'
} catch {
    Write-Output 'TLC_TRANSPORT_REFUSED'
    exit 2
} finally {
    # Stop relay first. Its lease independently expires even if this process
    # is killed. Never terminate unrelated containers or delete anything.
    if ($Started -and $null -ne $Proc -and -not $Proc.HasExited) {
        try {$Proc.StandardInput.WriteLine('TLC_STOP');$Proc.StandardInput.Flush()} catch {}
        try {$Proc.StandardInput.Close()} catch {}
        if (-not $Proc.WaitForExit(3000)) {try {$Proc.Kill()} catch {}}
    }
    if ($null -ne $Proc) {$Proc.Dispose()}
}
