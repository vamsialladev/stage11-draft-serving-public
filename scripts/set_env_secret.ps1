<#
.SYNOPSIS
  Put one secret into this folder's .env without it ever showing on screen, in chat, or in a log.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\set_env_secret.ps1 -Name RUNPOD_API_KEY
  (asks for the value with hidden typing; paste it and press Enter)

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\set_env_secret.ps1 -Name S11_VLLM_API_KEY -Generate
  (makes a new random 48-character key; nothing to paste)

.NOTES
  Replaces the NAME=... line if it exists, otherwise adds it. Prints only "set NAME in .env". .env is git-ignored;
  the script refuses to run if it isn't. Check afterwards with: python -m s11.preflight --profile gpu-runpod
#>
param(
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Z][A-Z0-9_]{2,63}$')][string]$Name,
    [switch]$Generate,
    [string]$EnvFile = ''  # tests only: a throwaway file instead of this folder's .env
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$envFile = if ($EnvFile) { $EnvFile } else { Join-Path $root '.env' }

if (-not $EnvFile) {
    Push-Location $root
    try {
        git check-ignore -q .env
        if ($LASTEXITCODE -ne 0) { throw '.env is not git-ignored here; stopping before writing any secret.' }
    } finally { Pop-Location }
}

if ($Generate) {
    $bytes = New-Object byte[] 36
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $value = [Convert]::ToBase64String($bytes).Replace('+', '-').Replace('/', '_')
} else {
    $secure = Read-Host -Prompt "Paste $Name (hidden) and press Enter" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
if ([string]::IsNullOrWhiteSpace($value)) { throw "No value given for $Name; .env unchanged." }
if ($value -match '[\r\n]') { throw "The value for $Name contains a line break; .env unchanged." }

$lines = @()
if (Test-Path $envFile) { $lines = @(Get-Content -LiteralPath $envFile -Encoding UTF8) }
$kept = @($lines | Where-Object { $_ -notmatch "^$Name=" })
$kept += "$Name=$value"
# UTF-8 without a byte-order mark: Windows PowerShell 5.1's -Encoding UTF8 adds one, which would corrupt the first
# setting's name for python-dotenv
[System.IO.File]::WriteAllLines($envFile, [string[]]$kept, (New-Object System.Text.UTF8Encoding($false)))
$value = $null
Write-Output "set $Name in .env"
