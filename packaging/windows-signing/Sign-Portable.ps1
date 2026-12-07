[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PortableDirectory,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{40}$')][string]$Thumbprint,
    [Parameter(Mandatory)][string]$OutputZip,
    [string]$SignTool = 'signtool.exe',
    [string]$TimestampUrl = 'http://timestamp.digicert.com'
)

$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $PortableDirectory).Path
if (-not (Test-Path -LiteralPath (Join-Path $source 'SOS-Watch.exe') -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $source '_internal') -PathType Container)) {
    throw 'Pass the extracted SOS-Watch folder containing SOS-Watch.exe and _internal.'
}
if ([IO.Path]::GetExtension($OutputZip) -ne '.zip' -or (Test-Path -LiteralPath $OutputZip)) {
    throw 'Choose a new output filename ending in .zip.'
}
$null = Get-Command $SignTool -ErrorAction Stop
$staging = Join-Path ([IO.Path]::GetTempPath()) ("sos-signed-" + [guid]::NewGuid())
$null = New-Item -ItemType Directory -Path $staging
$package = Join-Path $staging 'SOS-Watch'
Copy-Item -LiteralPath $source -Destination $package -Recurse

$binaries = Get-ChildItem -LiteralPath $package -Recurse -File |
    Where-Object { $_.Extension -in '.exe', '.dll', '.pyd' }
foreach ($binary in $binaries) {
    $signature = Get-AuthenticodeSignature -LiteralPath $binary.FullName
    if ($signature.Status -eq 'NotSigned') {
        & $SignTool sign /sha1 $Thumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 $binary.FullName
        if ($LASTEXITCODE -ne 0) { throw "Signing failed: $($binary.Name)" }
    }
    & $SignTool verify /pa $binary.FullName
    if ($LASTEXITCODE -ne 0) { throw "Signature verification failed: $($binary.Name)" }
}

$entry = Get-AuthenticodeSignature -LiteralPath (Join-Path $package 'SOS-Watch.exe')
if ($entry.Status -ne 'Valid' -or $entry.SignerCertificate.Thumbprint -ne $Thumbprint -or
    -not $entry.TimeStamperCertificate) {
    throw 'SOS-Watch.exe must have a valid, timestamped signature from the requested publisher.'
}
Compress-Archive -LiteralPath $package -DestinationPath $OutputZip
Get-FileHash -LiteralPath $OutputZip -Algorithm SHA256
