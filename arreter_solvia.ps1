# Arrêt fiable de Solvia : crée logs\STOP, laisse ~5 s aux lanceurs pour s'arrêter
# proprement, puis tue (arbre complet) ce qui reste : lanceurs lancer_session.ps1 et
# processus Python Solvia (record_session.py, solvia.py suivre, solvia.sticker) avec
# leurs enfants (codex app-server). Les autres processus codex (application Codex) ne
# sont pas touchés : seuls les descendants des processus Solvia sont tués.
param([int]$GraceSeconds = 5)
$ErrorActionPreference = 'SilentlyContinue'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$logDir = Join-Path $projectRoot 'logs'
if (-not (Test-Path -LiteralPath $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
$log = Join-Path $logDir 'arret_solvia.log'
function Log([string]$m) { Add-Content -LiteralPath $log -Encoding UTF8 -Value ("{0} {1}" -f (Get-Date -Format 's'), $m) }
New-Item -ItemType File -Path (Join-Path $logDir 'STOP') -Force | Out-Null

function Get-SolviaProcesses {
    Get-CimInstance Win32_Process | Where-Object {
        $c = [string]$_.CommandLine
        $_.ProcessId -ne $PID -and (
            (($_.Name -match '^(powershell|pwsh)\.exe$') -and ($c -match 'lancer_session\.ps1' -or $c -match 'lancer_conselor\.ps1')) -or
            (($_.Name -match '^python(w)?\.exe$') -and ($c -match 'record_session\.py' -or $c -match 'solvia\.py"?\s+suivre' -or $c -match 'solvia\.sticker'))
        )
    }
}

$deadline = (Get-Date).AddSeconds($GraceSeconds)
while ((Get-Date) -lt $deadline -and @(Get-SolviaProcesses).Count -gt 0) { Start-Sleep -Milliseconds 500 }

$all = @(Get-CimInstance Win32_Process)
function Get-Descendants([int]$root) {
    $out = @(); $queue = @($root)
    while ($queue.Count) { $cur=$queue[0]; $queue=@($queue | Select-Object -Skip 1)
        foreach ($c in $all | Where-Object { $_.ParentProcessId -eq $cur }) { $out += $c; $queue += $c.ProcessId } }
    return $out
}
$left = @(Get-SolviaProcesses)
foreach ($p in $left) {
    Log ("arrêt forcé PID {0} {1} : {2}" -f $p.ProcessId, $p.Name, $p.CommandLine)
    # Jamais le client PMU ni rien hors python/codex/conhost : pas de taskkill /T
    foreach ($d in (Get-Descendants $p.ProcessId)) {
        if ($d.Name -match '^(python(w)?|codex|conhost|powershell)\.exe$') { Stop-Process -Id $d.ProcessId -Force }
        else { Log ("épargné PID {0} {1}" -f $d.ProcessId, $d.Name) }
    }
    Stop-Process -Id $p.ProcessId -Force
}
if ($left.Count -eq 0) { Log 'arrêt propre (aucun processus restant)' }
