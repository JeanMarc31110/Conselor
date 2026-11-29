# A lancer une fois sur le PC Windows, depuis le dossier du programme.
# Copie le programme dans Bureau\Conselor et pose deux raccourcis sur le bureau.
$ErrorActionPreference = 'Stop'
$source = [IO.Path]::GetFullPath((Split-Path -Parent $MyInvocation.MyCommand.Path))
$desktop = [Environment]::GetFolderPath('Desktop')
$dest = Join-Path $desktop 'Conselor'

function Same-Folder([string]$Left, [string]$Right) {
    return [string]::Equals(
        [IO.Path]::GetFullPath($Left).TrimEnd('\'),
        [IO.Path]::GetFullPath($Right).TrimEnd('\'),
        [StringComparison]::OrdinalIgnoreCase
    )
}

if (-not (Same-Folder $source $dest)) {
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    & robocopy $source $dest /E /NFL /NDL /NJH /NJS /nc /ns /np `
        /XD .git .venv .codex .cursor .agents logs temp dist .pytest_cache __pycache__ captures `
        /XF *.sqlite* *.bak .env .env.*
    if ($LASTEXITCODE -ge 8) { throw "copie interrompue (robocopy $LASTEXITCODE)" }
    $global:LASTEXITCODE = 0
}

$shell = New-Object -ComObject WScript.Shell
function New-SilentShortcut([string]$Name, [string]$ScriptName, [string]$Description, [int]$WindowStyle) {
    $shortcut = $shell.CreateShortcut((Join-Path $desktop $Name))
    $shortcut.TargetPath = Join-Path $env:SystemRoot 'System32\wscript.exe'
    $shortcut.Arguments = '//B "' + (Join-Path $dest $ScriptName) + '"'
    $shortcut.WorkingDirectory = $dest
    $shortcut.WindowStyle = $WindowStyle
    $shortcut.Description = $Description
    $shortcut.Save()
}

New-SilentShortcut 'Conselor.lnk' 'Lancer Conselor.vbs' 'Lance Conselor en silence' 7
New-SilentShortcut 'Fermer Conselor.lnk' 'Fermer Conselor.vbs' 'Ferme Conselor sans fermer le poker' 7
Write-Host "Dossier : $dest"
Write-Host 'Raccourcis : Bureau\Conselor.lnk et Bureau\Fermer Conselor.lnk'
