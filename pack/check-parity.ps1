# Confirme que les deux archives sont celles du profil verrouillé de ce checkout.
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Create', 'Core')]
    [string]$Profile,
    [Parameter(Mandatory = $true)]
    [string]$ClientArchive,
    [string]$ServerArchive = (Join-Path $PSScriptRoot '../server/lab-pack.mrpack')
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
# Exact canonical build.py bytes. CI compares these to the current lock on every change.
$Expected = @{
    Create = '84a74cc10e9f72048c736faaff1a6207d00dfbb9744b5fc55459355791094a87'
    Core = 'bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e'
}
function Read-PackHash([string]$Path) {
    $file = Get-Item -LiteralPath $Path
    if ($file.PSIsContainer -or $file.Length -gt 1MB) { throw 'Archive invalide ou trop grande.' }
    # Use the built-in .NET API even in Windows PowerShell hosts without a loaded Utility module.
    $stream = [System.IO.File]::OpenRead($file.FullName)
    try {
        if ($stream.Length -gt 1MB) { throw 'Archive invalide ou trop grande.' }
        $hash = [System.Security.Cryptography.SHA256]::Create()
        try {
            return [System.BitConverter]::ToString($hash.ComputeHash($stream)).Replace('-', '')
        } finally {
            $hash.Dispose()
        }
    } finally {
        $stream.Dispose()
    }
}
try {
    $client = Read-PackHash $ClientArchive
    $server = Read-PackHash $ServerArchive
    if ($client -ne $server) {
        throw 'Archives client et serveur differentes.'
    }
    if ($client -ne $Expected[$Profile]) {
        throw "Les deux archives sont identiques, mais pas le profil $Profile de ce depot."
    }
    Write-Output "OK : client et serveur utilisent la meme archive du profil $Profile."
    exit 0
} catch {
    [Console]::Error.WriteLine("REFUS : " + $_.Exception.Message)
    exit 2
}
