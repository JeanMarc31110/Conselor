# Un seul Conselor. Un processus par client ouvert (PMU et PokerStars).
# Demarrage sans fenetre. Une icone reste dans la zone de notification.
# Un second lancement ne fait rien. logs\STOP arrete les deux.
$ErrorActionPreference = 'Stop'

if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
    Start-Process -FilePath 'powershell.exe' -WindowStyle Hidden -ArgumentList @(
        '-STA', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden',
        '-File', $MyInvocation.MyCommand.Path
    )
    exit 0
}

try {
    if (-not ('ConselorHide' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class ConselorHide {
    [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
}
'@
    }
    $console = [ConselorHide]::GetConsoleWindow()
    if ($console -ne [IntPtr]::Zero) { [void][ConselorHide]::ShowWindow($console, 0) }
} catch {}

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$logDir = Join-Path $projectRoot 'logs'
if (-not (Test-Path -LiteralPath $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
$log = Join-Path $logDir 'conselor.log'
function Write-Log([string]$Message) {
    Add-Content -LiteralPath $log -Encoding UTF8 -Value ("{0} {1}" -f (Get-Date -Format 's'), $Message)
}

$mutex = [Threading.Mutex]::new($false, 'Global\Conselor')
$owned = $false
try { $owned = $mutex.WaitOne(0) }
catch [Threading.AbandonedMutexException] { $owned = $true }
if (-not $owned) {
    Write-Log 'deja lance, second demarrage ignore'
    exit 0
}

Remove-Item -LiteralPath (Join-Path $logDir 'STOP') -Force -ErrorAction SilentlyContinue
Write-Log 'demarrage'

$python = @(
    (Join-Path $projectRoot '.venv\Scripts\python.exe'),
    (Join-Path $projectRoot '.venv\bin\python')
) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $python) { $python = 'python' }
Push-Location $projectRoot
try {
    & $python -m solvia.stars_hand_history | Out-Null
} catch {
    Write-Log ("import historiques PokerStars ignore : {0}" -f $_.Exception.Message)
} finally {
    Pop-Location
}

foreach ($site in @('pmu', 'pokerstars')) {
    Start-Process -FilePath 'powershell.exe' -WorkingDirectory $projectRoot -WindowStyle Hidden -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden',
        '-File', (Join-Path $projectRoot 'lancer_session.ps1'), '-Site', $site
    )
    Write-Log ("session {0} demandee" -f $site)
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
if (-not ('ConselorIconNative' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class ConselorIconNative {
    [DllImport("user32.dll")] public static extern bool DestroyIcon(IntPtr handle);
}
'@
}
if (-not ('ConselorTrayForm' -as [type])) {
    Add-Type -ReferencedAssemblies @('System.Windows.Forms', 'System.Drawing') -TypeDefinition @'
using System.Drawing;
using System.Windows.Forms;
public class ConselorTrayForm : Form {
    public ConselorTrayForm() {
        ShowInTaskbar = false;
        FormBorderStyle = FormBorderStyle.None;
        ShowIcon = false;
        Opacity = 0;
        Width = 1;
        Height = 1;
        StartPosition = FormStartPosition.Manual;
        Location = new Point(-32000, -32000);
    }
    protected override CreateParams CreateParams {
        get {
            CreateParams cp = base.CreateParams;
            cp.ExStyle |= 0x00000080;   // WS_EX_TOOLWINDOW : pas de bouton dans la barre des taches
            cp.ExStyle |= 0x08000000;   // WS_EX_NOACTIVATE
            return cp;
        }
    }
    protected override void SetVisibleCore(bool value) {
        if (!IsHandleCreated) CreateHandle();
        base.SetVisibleCore(false);
    }
}
'@
}

function New-ConselorIcon {
    $bmp = New-Object System.Drawing.Bitmap 32, 32
    $graphics = [System.Drawing.Graphics]::FromImage($bmp)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.Clear([System.Drawing.Color]::FromArgb(255, 12, 74, 46))
    $font = New-Object System.Drawing.Font 'Segoe UI', 16, ([System.Drawing.FontStyle]::Bold)
    $format = New-Object System.Drawing.StringFormat
    $format.Alignment = [System.Drawing.StringAlignment]::Center
    $format.LineAlignment = [System.Drawing.StringAlignment]::Center
    $graphics.DrawString('C', $font, [System.Drawing.Brushes]::White, (New-Object System.Drawing.RectangleF 0, 0, 32, 32), $format)
    $graphics.Dispose(); $font.Dispose(); $format.Dispose()
    $handle = $bmp.GetHicon()
    $source = [System.Drawing.Icon]::FromHandle($handle)
    $copy = New-Object System.Drawing.Icon $source, 32, 32
    $source.Dispose()
    $bmp.Dispose()
    [void][ConselorIconNative]::DestroyIcon($handle)
    return $copy
}

$icon = $null
try { $icon = New-ConselorIcon } catch { $icon = [System.Drawing.SystemIcons]::Application }
$form = New-Object ConselorTrayForm
$notify = New-Object System.Windows.Forms.NotifyIcon
$notify.Icon = $icon
$notify.Text = 'Conselor'
$notify.Visible = $true
$notify.Visible = $false
Start-Sleep -Milliseconds 300
$notify.Text = 'Conselor'
$notify.Visible = $true
Write-Log 'icone notification'

$stop = Join-Path $logDir 'STOP'
$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 1000
$timer.Add_Tick({
    if (Test-Path -LiteralPath $stop -PathType Leaf) {
        $timer.Stop()
        $notify.Visible = $false
        $notify.Dispose()
        Write-Log 'STOP vu, le superviseur s arrete'
        try { $mutex.ReleaseMutex() } catch {}
        [System.Windows.Forms.Application]::Exit()
    }
})
$timer.Start()
[System.Windows.Forms.Application]::Run($form)
exit 0
