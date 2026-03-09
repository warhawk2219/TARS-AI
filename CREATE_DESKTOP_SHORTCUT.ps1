# TARS — Create Desktop Shortcut with Ghost Icon
# Run this ONCE: Right-click → Run with PowerShell
# It will create a TARS shortcut on your Desktop with the Ghost image as the icon

$ErrorActionPreference = "Stop"

# ── Paths ──────────────────────────────────────────────────────────────────
$ScriptDir  = Split-Path -Parent $MyInvocation.MyCommand.Definition
$Launcher   = Join-Path $ScriptDir "TARS_Launcher.vbs"
$IconFile   = Join-Path $ScriptDir "tars_offline\assets\ghost.ico"
$Desktop    = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "TARS.lnk"

# ── Checks ──────────────────────────────────────────────────────────────────
if (-not (Test-Path $Launcher)) {
    Write-Host "ERROR: TARS_Launcher.vbs not found in $ScriptDir" -ForegroundColor Red
    Write-Host "Run this script from inside the tars_app folder." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

if (-not (Test-Path $IconFile)) {
    Write-Host "WARNING: ghost.ico not found — shortcut will use default icon." -ForegroundColor Yellow
    $IconFile = $null
}

# ── Create shortcut ──────────────────────────────────────────────────────────
$WS = New-Object -ComObject WScript.Shell
$SC = $WS.CreateShortcut($ShortcutPath)

$SC.TargetPath       = "wscript.exe"
$SC.Arguments        = "`"$Launcher`""
$SC.WorkingDirectory = $ScriptDir
$SC.Description      = "TARS — Tactical Autonomous Response System"

if ($IconFile) {
    $SC.IconLocation = "$IconFile,0"
}

$SC.Save()

Write-Host ""
Write-Host "  ✓ TARS shortcut created on Desktop!" -ForegroundColor White
Write-Host "  Icon: Ghost (MW2)" -ForegroundColor Gray
Write-Host "  Target: $Launcher" -ForegroundColor Gray
Write-Host ""
Write-Host "  Double-click TARS on your Desktop to launch." -ForegroundColor White
Write-Host ""
Read-Host "Press Enter to close"
