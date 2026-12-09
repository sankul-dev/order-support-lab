# Runs the v2 (hard) evaluation: rules vs Groq free tier. Costs nothing.
# Usage (PowerShell, in this folder):   .\run_hard_eval.ps1
# If Windows blocks scripts:            powershell -ExecutionPolicy Bypass -File .\run_hard_eval.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not $env:GROQ_API_KEY) {
    $sec = Read-Host "Paste your Groq key (hidden, not saved)" -AsSecureString
    $env:GROQ_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
}
py -3.12 -m eval.hard_scenarios --outdir hard
py -3.12 -m eval.hard_eval hard --llm --provider groq
Remove-Item Env:GROQ_API_KEY
Write-Host "`nDone. Results: hard\results.md (table) and hard\results.json (details)."
