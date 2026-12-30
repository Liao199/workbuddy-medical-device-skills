#requires -Version 5.1
<#
.SYNOPSIS
Install the five medical-device skills into the current user's WorkBuddy directory.

.EXAMPLE
.\install.ps1 -DryRun
.\install.ps1 -WorkBuddyHome 'D:\workbuddy-home'
#>
param(
    [string]$WorkBuddyHome = "",
    [string[]]$Only = @(),
    [switch]$DryRun,
    [switch]$NoBackup
)

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$python = $null
foreach ($candidate in @("python", "py")) {
    $command = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($command) { $python = $command; break }
}
if (-not $python) {
    throw "Python 3.10 or newer was not found. Install Python 3, reopen PowerShell, and run this script again."
}

$arguments = @("-X", "utf8", (Join-Path $PSScriptRoot "scripts\install.py"))
if ($WorkBuddyHome) { $arguments += @("--home", $WorkBuddyHome) }
foreach ($name in $Only) { $arguments += @("--only", $name) }
if ($DryRun) { $arguments += "--dry-run" }
if ($NoBackup) { $arguments += "--no-backup" }
& $python.Source @arguments
if ($LASTEXITCODE -ne 0) {
    throw "Skill installation failed with exit code $LASTEXITCODE."
}
