#requires -Version 5.1
<#
.SYNOPSIS
Download the published WorkBuddy skill package from GitHub and install it.

.EXAMPLE
irm https://github.com/Liao199/workbuddy-medical-device-skills/releases/download/0.5.1-workbuddy.1/install-online-0.5.1.ps1 | iex
#>
[CmdletBinding()]
param(
    [string]$RepositoryUrl = "https://github.com/Liao199/workbuddy-medical-device-skills",
    [string]$Branch = "main",
    [string]$WorkBuddyHome = ""
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch {
    # Newer runtimes can already have a suitable TLS default.
}

function Invoke-PackageDownload {
    param(
        [Parameter(Mandatory = $true)][string]$Uri,
        [Parameter(Mandatory = $true)][string]$OutFile,
        [int]$Attempts = 4
    )
    for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
        try {
            Invoke-WebRequest -Uri $Uri -OutFile $OutFile -UseBasicParsing -ErrorAction Stop
            if ((Test-Path -LiteralPath $OutFile -PathType Leaf) -and (Get-Item -LiteralPath $OutFile).Length -gt 0) {
                return
            }
            throw "Downloaded package is empty."
        } catch {
            if ($attempt -eq $Attempts) { throw }
            Write-Warning "Download attempt $attempt failed; retrying."
            Start-Sleep -Seconds (2 * $attempt)
        }
    }
}

$RepositoryUrl = $RepositoryUrl.TrimEnd("/")
if ($RepositoryUrl -notmatch "^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$") {
    throw "RepositoryUrl must be a canonical https://github.com/<owner>/<repo> URL."
}
if ($Branch -notmatch "^[A-Za-z0-9._/-]+$" -or $Branch.Contains("..")) {
    throw "Branch contains unsupported characters."
}

$tempRoot = Join-Path ([IO.Path]::GetTempPath()) ("workbuddy-medical-install-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null
try {
    $zipPath = Join-Path $tempRoot "package.zip"
    $archiveUrl = "$RepositoryUrl/archive/refs/heads/$Branch.zip"
    Write-Host "Downloading $archiveUrl"
    Invoke-PackageDownload -Uri $archiveUrl -OutFile $zipPath
    Expand-Archive -LiteralPath $zipPath -DestinationPath $tempRoot -Force
    $directories = @(Get-ChildItem -LiteralPath $tempRoot -Directory)
    if ($directories.Count -ne 1) {
        throw "Expected one extracted source directory, found $($directories.Count)."
    }
    $installer = Join-Path $directories[0].FullName "install.ps1"
    if (-not (Test-Path -LiteralPath $installer -PathType Leaf)) {
        throw "The downloaded archive does not contain install.ps1."
    }
    $installParameters = @{}
    if ($WorkBuddyHome) { $installParameters.WorkBuddyHome = $WorkBuddyHome }
    & $installer @installParameters
} finally {
    if (Test-Path -LiteralPath $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
