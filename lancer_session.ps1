[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$NoSticker,
    [double]$MaxMo = 480,
    [string]$SessionDir,
    [Parameter(DontShow = $true)][string]$RecordCommand = 'python',
    [Parameter(DontShow = $true)][string[]]$RecordArguments = @('-u'),
    [Parameter(DontShow = $true)][string]$RecordScript = 'record_session.py',
    [Parameter(DontShow = $true)][string]$FollowCommand,
    [Parameter(DontShow = $true)][string[]]$FollowArguments = @('-u'),
    [Parameter(DontShow = $true)][string]$FollowScript = 'solvia.py',
    [Parameter(DontShow = $true)][int]$PollIntervalSeconds = 10,
    [Parameter(DontShow = $true)][int]$CaptureTimeoutSeconds = 60,
    [Parameter(DontShow = $true)][string]$PmuProcessName = 'pokerclient',
    [Parameter(DontShow = $true)][int]$PmuCheckSeconds = 12,
    [Parameter(DontShow = $true)][int]$RestartBackoffSeconds = 10,
    [string]$Site = ''
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
[Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if ($Site -in @('pmu', 'pokerstars')) {
    $env:SOLVIA_SITE = $Site
    $env:SOLVIA_HUD_DB = Join-Path $projectRoot "data\$Site\hud_cash.sqlite3"
    $env:SOLVIA_HUD_DB_TOURNAMENT = Join-Path $projectRoot "data\$Site\hud_mtt.sqlite3"
    $env:SOLVIA_HUD_DB_JACKPOT = Join-Path $projectRoot "data\$Site\hud_jackpot.sqlite3"
    $env:SOLVIA_NOTES_DB = Join-Path $projectRoot "data\$Site\notes.sqlite3"
}
$ReaderDir = Join-Path $projectRoot 'solvia\table_reader'
if (-not (Test-Path -LiteralPath $ReaderDir -PathType Container)) {
    throw "Lecteur de table introuvable : $ReaderDir"
}
$ReaderDir = [IO.Path]::GetFullPath($ReaderDir)
if ([string]::IsNullOrWhiteSpace($FollowCommand)) {
    $candidates = @(
        (Join-Path $projectRoot '.venv\Scripts\python.exe'),
        (Join-Path $projectRoot '.venv\bin\python')
    )
    $FollowCommand = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if ([string]::IsNullOrWhiteSpace($FollowCommand)) {
        $FollowCommand = 'python'
    }
}
if ($RecordCommand -eq 'python') {
    $RecordCommand = $FollowCommand
}
$requiredEnvironment = [ordered]@{
    POKERLIVE_SNAPSHOT_BUDGET_MS = '250'
    POKERLIVE_SNAPSHOT_ONE_TABLE_PER_TICK = '1'
    POKERLIVE_SKIP_REPLAYER_WINDOWS = '1'
    POKERLIVE_SNAPSHOT_HERO_PRIORITY = '1'
    POKERLIVE_RECONCILE_PENDING_AMOUNTS = '1'
    POKERLIVE_RETAIN_FOLDED_PARTICIPANTS = '1'
    POKERLIVE_RESOLVE_ALLIN_LABEL = '1'
    POKERLIVE_RECOVER_MISSING_CHECKS = '1'
    POKERLIVE_HISTORY_POT_GUARD = '1'
    POKERLIVE_RECOVER_BB_PREFLOP_CHECK = '1'
    POKERLIVE_RECOVER_MISSING_ACTIONS = '1'
    POKERLIVE_RECOVER_BLIND_BASELINE = '1'
    POKERLIVE_INFER_CLOSING_CALLS = '1'
    OMP_NUM_THREADS = '1'
    OPENBLAS_NUM_THREADS = '1'
    MKL_NUM_THREADS = '1'
    PYTHONIOENCODING = 'utf-8'
}

if ($MaxMo -le 0) { throw '-MaxMo doit être supérieur à 0.' }
if ($PollIntervalSeconds -lt 1) { throw 'Intervalle de surveillance invalide : valeur minimum 1 seconde.' }
if ($CaptureTimeoutSeconds -lt 1 -or $CaptureTimeoutSeconds -gt 60) {
    throw 'Delai de capture invalide : utiliser une valeur de 1 a 60 secondes.'
}
if ([string]::IsNullOrWhiteSpace($SessionDir)) {
    $label = if ($Site) { $Site } else { 'auto' }
    $SessionDir = Join-Path $projectRoot (Join-Path 'logs\sessions' ((Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '-' + $label))
} elseif (-not [IO.Path]::IsPathRooted($SessionDir)) {
    $SessionDir = Join-Path $projectRoot $SessionDir
}
$SessionDir = [IO.Path]::GetFullPath($SessionDir)

function Get-EffectiveEnvironment {
    $result = [ordered]@{}
    foreach ($name in $requiredEnvironment.Keys) {
        $existing = Get-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
        if ($null -ne $existing) { $result[$name] = $existing.Value }
        else { $result[$name] = $requiredEnvironment[$name] }
    }
    return $result
}

function Quote-NativeArgument([string]$Value) {
    if ($Value.Length -gt 0 -and $Value -notmatch '[\s"]') { return $Value }
    $builder = [Text.StringBuilder]::new()
    [void]$builder.Append('"')
    $slashes = 0
    foreach ($character in $Value.ToCharArray()) {
        if ($character -eq '\') { $slashes++; continue }
        if ($character -eq '"') {
            [void]$builder.Append(('\' * (2 * $slashes + 1)))
            [void]$builder.Append('"')
            $slashes = 0
            continue
        }
        if ($slashes) { [void]$builder.Append(('\' * $slashes)); $slashes = 0 }
        [void]$builder.Append($character)
    }
    if ($slashes) { [void]$builder.Append(('\' * (2 * $slashes))) }
    [void]$builder.Append('"')
    return $builder.ToString()
}

function Format-Command([string]$Executable, [string[]]$Arguments) {
    return (@(Quote-NativeArgument $Executable) + @($Arguments | ForEach-Object { Quote-NativeArgument ([string]$_) })) -join ' '
}

$globalStop = Join-Path $projectRoot 'logs\STOP'

function Test-StopRequested {
    # STOP du dossier de session, ou logs\STOP (raccourci d'arrêt)
    return (Test-Path -LiteralPath (Join-Path $SessionDir 'STOP') -PathType Leaf) -or
           (Test-Path -LiteralPath $globalStop -PathType Leaf)
}

function Test-StickerEnabled {
    return (-not $NoSticker) -and ($env:SOLVIA_STICKER -ne '0')
}

if ($DryRun) {
    Write-Output 'Mode : DryRun (aucun processus ni dossier créé)'
    Write-Output "Lecteur : $ReaderDir"
    Write-Output "Session : $SessionDir"
    Write-Output 'Variables effectives pour les enfants :'
    foreach ($entry in (Get-EffectiveEnvironment).GetEnumerator()) {
        Write-Output ("  {0}={1}" -f $entry.Key, $entry.Value)
    }
    Write-Output ("Enregistreur : {0}" -f (Format-Command $RecordCommand (@($RecordArguments) + @($RecordScript))))
    Write-Output ("Suivi : {0}" -f (Format-Command $FollowCommand (@($FollowArguments) + @($FollowScript, 'suivre', '<capture>.decisions.jsonl', '--suivre', '--depuis-la-fin'))))
    Write-Output ("Sticker : {0}" -f $(if (Test-StickerEnabled) { Format-Command $FollowCommand (@($FollowArguments) + @('-m', 'solvia.sticker', '--follow', (Join-Path $SessionDir 'sticker.jsonl'))) } else { 'desactive' }))
    Write-Output "Capture : $ReaderDir\captures\session-*.jsonl"
    Write-Output "Decisions : $ReaderDir\captures\session-*.decisions.jsonl"
    Write-Output "Limite : $MaxMo Mo ; attente capture : $CaptureTimeoutSeconds s ; surveillance : $PollIntervalSeconds s"
    Write-Output 'Sorties : logs record/follow dans le dossier de session ; suivi JSON dans follow-*.jsonl ; erreurs dans *.err.log'
    exit 0
}

foreach ($name in $requiredEnvironment.Keys) {
    if ($null -eq (Get-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue)) {
        Set-Item -LiteralPath "Env:$name" -Value $requiredEnvironment[$name]
    }
}
# Instance unique : mutex nommé + contrôle des autres lanceurs vivants.
$script:instanceMutex = $null
function Write-LauncherRefusal([string]$Reason) {
    try {
        $logDir = Join-Path $projectRoot 'logs'
        if (-not (Test-Path -LiteralPath $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
        Add-Content -LiteralPath (Join-Path $logDir 'lanceur_refus.log') -Encoding UTF8 -Value ("{0} PID {1} : démarrage refusé ({2})" -f (Get-Date -Format 's'), $PID, $Reason)
    } catch { }
}
$mutexOwned = $false
$mutexName = if ($Site) { "Global\Conselor-$Site" } else { 'Global\Conselor' }
$script:instanceMutex = [Threading.Mutex]::new($false, $mutexName)
try { $mutexOwned = $script:instanceMutex.WaitOne(0) }
catch [Threading.AbandonedMutexException] { $mutexOwned = $true }
if (-not $mutexOwned) {
    Write-LauncherRefusal "mutex $mutexName déjà détenu"
    exit 0
}
$otherLaunchers = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe' OR Name='pwsh.exe'" -ErrorAction SilentlyContinue |
    Where-Object {
        $_.ProcessId -ne $PID -and $_.CommandLine -match 'lancer_session\.ps1' -and $_.CommandLine -notmatch '-DryRun' -and
        ((-not $Site) -or ($_.CommandLine -match [regex]::Escape("-Site $Site")))
    })
if ($otherLaunchers.Count -gt 0) {
    Write-LauncherRefusal ("autre lanceur actif : PID {0}" -f (($otherLaunchers | ForEach-Object { $_.ProcessId }) -join ', '))
    try { $script:instanceMutex.ReleaseMutex() } catch { }
    exit 0
}
New-Item -ItemType Directory -Path $SessionDir -Force | Out-Null
# Le superviseur enlève STOP au lancement. Une session de room ne le fait pas,
# sinon la deuxième room annulerait une fermeture.
if (-not $Site) {
    Remove-Item -LiteralPath $globalStop -Force -ErrorAction SilentlyContinue
}

$script:ownedProcesses = [Collections.Generic.List[object]]::new()
$script:recordProcess = $null
$script:followProcess = $null
$script:capturePath = ''
$script:restartCount = 0
$script:adviceCount = 0L
$script:adviceOffset = 0L
$script:recordNumber = 0
$script:followNumber = 0
$script:lastRecordPid = 'aucun'
$script:lastFollowPid = 'aucun'
$script:stopping = $false

function Get-ProcessIdentity($Process, [string]$ExecutablePath) {
    return [pscustomobject]@{
        Id = $Process.Id
        StartTicks = $Process.StartTime.ToUniversalTime().Ticks
        ExecutablePath = [IO.Path]::GetFullPath($ExecutablePath)
    }
}

function Start-LoggedProcess(
    [string]$Executable,
    [string[]]$Arguments,
    [string]$WorkingDirectory,
    [string]$StdoutPath,
    [string]$StderrPath
) {
    $resolved = Get-Command $Executable -ErrorAction Stop
    if ($resolved.CommandType -eq 'Application') { $filePath = $resolved.Source }
    else { throw "La commande doit être un exécutable : $Executable" }
    $argumentLine = (@($Arguments | ForEach-Object { Quote-NativeArgument ([string]$_) })) -join ' '
    $process = Start-Process -FilePath $filePath -ArgumentList $argumentLine -WorkingDirectory $WorkingDirectory `
        -RedirectStandardOutput $StdoutPath -RedirectStandardError $StderrPath -PassThru -WindowStyle Hidden
    $identity = Get-ProcessIdentity $process $filePath
    $script:ownedProcesses.Add($identity)
    return $process
}

function Get-CaptureFiles {
    $found = @()
    foreach ($directoryName in @('Captures', 'captures')) {
        $directory = Join-Path $ReaderDir $directoryName
        if (Test-Path -LiteralPath $directory -PathType Container) {
            $found += Get-ChildItem -LiteralPath $directory -File -Filter 'session-*.jsonl' -ErrorAction SilentlyContinue | Where-Object { $_.Name -notlike '*.decisions*' }
        }
    }
    return $found
}

function Write-SessionStatus([string]$State) {
    $sizeBytes = 0L
    if ($script:capturePath -and (Test-Path -LiteralPath $script:capturePath -PathType Leaf)) {
        $sizeBytes = (Get-Item -LiteralPath $script:capturePath).Length
    }
    $recordPid = if ($script:recordProcess -and -not $script:recordProcess.HasExited) { $script:recordProcess.Id } else { 'aucun' }
    $followPid = if ($script:followProcess -and -not $script:followProcess.HasExited) { $script:followProcess.Id } else { 'aucun' }
    $contents = @(
        "etat=$State"
        "pid_record=$recordPid"
        "pid_suivi=$followPid"
        "dernier_pid_record=$script:lastRecordPid"
        "dernier_pid_suivi=$script:lastFollowPid"
        "capture=$script:capturePath"
        "taille_octets=$sizeBytes"
        "conseils=$script:adviceCount"
        "relances=$script:restartCount"
        "mis_a_jour=$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))"
    ) -join "`n"
    $tempStatus = Join-Path $SessionDir 'status.txt.tmp'
    [IO.File]::WriteAllText($tempStatus, $contents + "`n", [Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tempStatus -Destination (Join-Path $SessionDir 'status.txt') -Force
}

function Start-Recorder {
    $script:recordNumber++
    $stdout = Join-Path $SessionDir ("record-{0:D3}.out.log" -f $script:recordNumber)
    $stderr = Join-Path $SessionDir ("record-{0:D3}.err.log" -f $script:recordNumber)
    $script:recordStartedUtc = [DateTime]::UtcNow
    $script:recordStartedSecond = (Get-Date).ToString('yyyyMMdd-HHmmss')
    $recordArgs = @($RecordArguments) + @($RecordScript)
    $script:recordProcess = Start-LoggedProcess $RecordCommand $recordArgs $ReaderDir $stdout $stderr
    $script:lastRecordPid = $script:recordProcess.Id
    Write-Output ("Enregistreur démarré : PID {0}" -f $script:recordProcess.Id)
}

function Wait-ForCapture {
    $deadline = [DateTime]::UtcNow.AddSeconds($CaptureTimeoutSeconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        $exited = $script:recordProcess.HasExited
        $siteSuffix = if ($Site -in @('pmu', 'pokerstars')) { "-$Site.jsonl" } else { $null }
        $candidate = Get-CaptureFiles | Where-Object {
            $_.CreationTimeUtc -gt $script:recordStartedUtc -and
            ((-not $siteSuffix) -or $_.Name.EndsWith($siteSuffix))
        } | Sort-Object CreationTimeUtc -Descending | Select-Object -First 1
        if ($candidate) { return $candidate.FullName }
        if ($exited) {
            throw ("record_session s'est termine (code {0}) avant de creer une nouvelle capture." -f $script:recordProcess.ExitCode)
        }
        Start-Sleep -Milliseconds 250
    }
    throw "Aucune nouvelle capture session-*.jsonl n'est apparue dans les $CaptureTimeoutSeconds secondes."
}

function Start-Follower([string]$Capture) {
    $script:followNumber++
    $stdout = Join-Path $SessionDir ("follow-{0:D3}.jsonl" -f $script:followNumber)
    $stderr = Join-Path $SessionDir ("follow-{0:D3}.err.log" -f $script:followNumber)
    $decisions = if ($Capture.EndsWith('.jsonl')) { $Capture.Substring(0, $Capture.Length - 6) + '.decisions.jsonl' } else { $Capture + '.decisions.jsonl' }
    if (-not (Test-Path -LiteralPath $decisions)) {
        New-Item -ItemType File -Path $decisions -Force | Out-Null
    }
    $followArgs = @($FollowArguments) + @($FollowScript, 'suivre', $decisions, '--suivre', '--depuis-la-fin')
    if (Test-StickerEnabled) {
        $env:SOLVIA_STICKER_LOG = Join-Path $SessionDir 'sticker.jsonl'
    }
    $script:followProcess = Start-LoggedProcess $FollowCommand $followArgs $projectRoot $stdout $stderr
    $script:lastFollowPid = $script:followProcess.Id
    $script:adviceOffset = 0L
    Write-Output ("Suivi démarré : PID {0} ; capture {1}" -f $script:followProcess.Id, $Capture)
    if (Test-StickerEnabled) {
        # Sticker de conseil (fenetre separee, lecture seule des fenetres PMU)
        $sOut = Join-Path $SessionDir ("sticker-{0:D3}.out.log" -f $script:followNumber)
        $sErr = Join-Path $SessionDir ("sticker-{0:D3}.err.log" -f $script:followNumber)
        $stickerArgs = @($FollowArguments) + @('-m', 'solvia.sticker', '--follow', (Join-Path $SessionDir 'sticker.jsonl'))
        $sticker = Start-LoggedProcess $FollowCommand $stickerArgs $projectRoot $sOut $sErr
        Write-Output ("Sticker démarré : PID {0}" -f $sticker.Id)
    }
}

function Update-AdviceCount {
    $path = Join-Path $SessionDir ("follow-{0:D3}.jsonl" -f $script:followNumber)
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return }
    $stream = [IO.File]::Open($path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
    try {
        [void]$stream.Seek($script:adviceOffset, [IO.SeekOrigin]::Begin)
        while (($byte = $stream.ReadByte()) -ne -1) {
            if ($byte -eq 10) { $script:adviceCount++ }
        }
        $script:adviceOffset = $stream.Position
    } finally { $stream.Dispose() }
}

function Stop-PidIfOwned($Identity) {
    try {
        $process = Get-Process -Id $Identity.Id -ErrorAction Stop
        if ($process.ProcessName -ine [IO.Path]::GetFileNameWithoutExtension($Identity.ExecutablePath) -or
            [Math]::Abs($process.StartTime.ToUniversalTime().Ticks - [long]$Identity.StartTicks) -gt [TimeSpan]::TicksPerSecond) { return }
        Stop-Process -Id $Identity.Id -Force -ErrorAction SilentlyContinue
        Wait-Process -Id $Identity.Id -Timeout 3 -ErrorAction SilentlyContinue
    } catch { }
}

function Get-ProcessTreeSnapshot {
    if (-not ('SessionLauncherNative' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;

public sealed class SessionProcessInfo {
    public int ProcessId;
    public int ParentProcessId;
    public string Name;
}

public static class SessionLauncherNative {
    private const uint SnapshotProcesses = 0x00000002;
    private static readonly IntPtr InvalidHandle = new IntPtr(-1);

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct ProcessEntry32 {
        public uint Size;
        public uint Usage;
        public uint ProcessId;
        public IntPtr DefaultHeapId;
        public uint ModuleId;
        public uint Threads;
        public uint ParentProcessId;
        public int BasePriority;
        public uint Flags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Name;
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr CreateToolhelp32Snapshot(uint flags, uint processId);
    [DllImport("kernel32.dll", EntryPoint = "Process32FirstW", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool Process32First(IntPtr snapshot, ref ProcessEntry32 entry);
    [DllImport("kernel32.dll", EntryPoint = "Process32NextW", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool Process32Next(IntPtr snapshot, ref ProcessEntry32 entry);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool CloseHandle(IntPtr handle);

    public static Dictionary<int, SessionProcessInfo> GetSnapshot() {
        IntPtr snapshot = CreateToolhelp32Snapshot(SnapshotProcesses, 0);
        if (snapshot == InvalidHandle) throw new Win32Exception(Marshal.GetLastWin32Error());
        try {
            var result = new Dictionary<int, SessionProcessInfo>();
            var entry = new ProcessEntry32();
            entry.Size = (uint)Marshal.SizeOf(typeof(ProcessEntry32));
            if (!Process32First(snapshot, ref entry)) throw new Win32Exception(Marshal.GetLastWin32Error());
            do {
                var item = new SessionProcessInfo();
                item.ProcessId = unchecked((int)entry.ProcessId);
                item.ParentProcessId = unchecked((int)entry.ParentProcessId);
                item.Name = entry.Name;
                result[item.ProcessId] = item;
                entry.Size = (uint)Marshal.SizeOf(typeof(ProcessEntry32));
            } while (Process32Next(snapshot, ref entry));
            return result;
        } finally { CloseHandle(snapshot); }
    }
}
'@
    }
    return [SessionLauncherNative]::GetSnapshot()
}

function Stop-OwnedProcess($Identity) {
    # Les seuls descendants pris en compte sont des processus Python dont la chaîne
    # ParentProcessId remonte au PID lancé par ce script.
    try {
        $all = Get-ProcessTreeSnapshot
        $rootIsAlive = $all.ContainsKey([int]$Identity.Id)
        if ($rootIsAlive) {
            $rootProcess = Get-Process -Id $Identity.Id -ErrorAction Stop
            if ($rootProcess.ProcessName -ine [IO.Path]::GetFileNameWithoutExtension($Identity.ExecutablePath) -or
                [Math]::Abs($rootProcess.StartTime.ToUniversalTime().Ticks - [long]$Identity.StartTicks) -gt [TimeSpan]::TicksPerSecond) { return }
        }
        $parentIds = [Collections.Generic.Queue[int]]::new()
        $parentIds.Enqueue([int]$Identity.Id)
        $children = [Collections.Generic.List[int]]::new()
        while ($parentIds.Count -gt 0) {
            $parent = $parentIds.Dequeue()
            foreach ($item in $all.Values) {
                if ($item.ParentProcessId -eq $parent -and $item.Name -match '^python(w)?\.exe$') {
                    $children.Add([int]$item.ProcessId)
                    $parentIds.Enqueue([int]$item.ProcessId)
                }
            }
        }
        $childIds = @($children | Select-Object -Unique)
        [array]::Reverse($childIds)
        foreach ($childId in $childIds) {
            Stop-Process -Id $childId -Force -ErrorAction SilentlyContinue
        }
        if ($rootIsAlive) { Stop-PidIfOwned $Identity }
    } catch {
        # Si WMI est inaccessible, ne tuer que le PID racine après contrôle de l'exécutable et du démarrage.
        Stop-PidIfOwned $Identity
    }
}

function Stop-CurrentProcesses {
    foreach ($identity in $script:ownedProcesses.ToArray()) {
        Stop-OwnedProcess $identity
    }
    $script:ownedProcesses.Clear()
    $script:recordProcess = $null
    $script:followProcess = $null
}

function Get-RunningRoom {
    # Auto: PokerStars.exe ou pokerclient.exe. SOLVIA_SITE force la room si pose (sauf auto).
    $forced = ""
    if ($null -ne $env:SOLVIA_SITE) { $forced = $env:SOLVIA_SITE.ToString().Trim().ToLower() }
    $stars = @(Get-Process -Name "PokerStars","PokerStarsOpenGL" -ErrorAction SilentlyContinue)
    $pmu = @(Get-Process -Name $PmuProcessName -ErrorAction SilentlyContinue)
    if ($forced -in @("pokerstars", "stars", "ps")) {
        if ($stars.Count -gt 0) {
            $n = ($stars | Select-Object -First 1).ProcessName
            return [pscustomobject]@{ Name = $n; Site = "pokerstars" }
        }
        return $null
    }
    if ($forced -in @("pmu", "pokerclient")) {
        if ($pmu.Count -gt 0) { return [pscustomobject]@{ Name = $PmuProcessName; Site = "pmu" } }
        return $null
    }
    if ($stars.Count -gt 0 -and $pmu.Count -eq 0) {
        $n = ($stars | Select-Object -First 1).ProcessName
        return [pscustomobject]@{ Name = $n; Site = "pokerstars" }
    }
    if ($pmu.Count -gt 0 -and $stars.Count -eq 0) {
        return [pscustomobject]@{ Name = $PmuProcessName; Site = "pmu" }
    }
    if ($pmu.Count -gt 0 -and $stars.Count -gt 0) {
        # Les deux ouverts : PMU par defaut (historique).
        return [pscustomobject]@{ Name = $PmuProcessName; Site = "pmu" }
    }
    return $null
}

function Wait-ForPmu {
    # Attend n'importe quelle room connue, puis laisse Python brancher le lecteur.
    $announced = $false
    while ($true) {
        $room = Get-RunningRoom
        if ($null -ne $room) {
            if ($announced) { Write-Host ("{0} detecte : demarrage ({1})." -f $room.Name, $room.Site) }
            else { Write-Host ("Room detectee : {0} ({1})" -f $room.Name, $room.Site) }
            # Propager la room detectee aux enfants (record_session / solvia).
            if ([string]::IsNullOrWhiteSpace($env:SOLVIA_SITE) -or $env:SOLVIA_SITE.ToString().Trim().ToLower() -eq "auto") {
                Set-Item -LiteralPath "Env:SOLVIA_SITE" -Value $room.Site
            }
            return $true
        }
        if (Test-StopRequested) { return $false }
        if (-not $announced) {
            Write-Host ("Aucune room : attente de pokerclient.exe ou PokerStars/PokerStarsOpenGL.exe (toutes les {0} s)" -f $PmuCheckSeconds)
            Write-SessionStatus 'attente_pmu' | Out-Null
            $announced = $true
        }
        Start-Sleep -Seconds $PmuCheckSeconds
    }
}


function Wait-Backoff([int]$Seconds) {
    $deadline = [DateTime]::UtcNow.AddSeconds($Seconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        if (Test-StopRequested) { return $false }
        Start-Sleep -Seconds 1
    }
    return $true
}

$script:fastFails = 0

try {
    Write-Output "Session : $SessionDir"
    if (-not (Wait-ForPmu)) { Write-SessionStatus 'arrete'; Write-Output 'Arret demande avant PMU.'; exit 0 }
    Start-Recorder
    while ($true) {
        $capture = Wait-ForCapture
        $script:capturePath = $capture
        Start-Follower $capture
        Write-SessionStatus 'en_cours'

        $restartReason = $null
        while (-not $restartReason) {
            Start-Sleep -Seconds $PollIntervalSeconds
            Update-AdviceCount
            if (Test-StopRequested) { break }
            if (Test-Path -LiteralPath $capture -PathType Leaf) {
                $sizeMo = (Get-Item -LiteralPath $capture).Length / 1MB
                if ($sizeMo -gt $MaxMo) { $restartReason = "capture supérieure à $MaxMo Mo" }
            }
            if (-not $restartReason -and $script:recordProcess.HasExited) {
                $restartReason = "record_session terminé (code $($script:recordProcess.ExitCode))"
            }
            Write-SessionStatus $(if ($restartReason) { 'relance' } else { 'en_cours' })
        }
        if (Test-StopRequested) { break }

        Write-Output "Relance : $restartReason"
        Stop-CurrentProcesses
        $script:restartCount++
        Write-SessionStatus 'relance'
        # echecs rapides repetes de l'enregistreur: delai croissant (10, 20, 40 ... 300 s)
        $ranSeconds = ([DateTime]::UtcNow - $script:recordStartedUtc).TotalSeconds
        if ($restartReason -like 'record_session*' -and $ranSeconds -lt 60) { $script:fastFails++ } else { $script:fastFails = 0 }
        if ($script:fastFails -gt 0 -and $RestartBackoffSeconds -gt 0) {
            $pause = [Math]::Min(300, $RestartBackoffSeconds * [Math]::Pow(2, $script:fastFails - 1))
            Write-Output ("Enregistreur arrete trop vite ({0} fois) : pause {1} s" -f $script:fastFails, $pause)
            if (-not (Wait-Backoff $pause)) { break }
        }
        if (-not (Wait-ForPmu)) { break }
        while ((Get-Date).ToString('yyyyMMdd-HHmmss') -eq $script:recordStartedSecond) {
            Start-Sleep -Milliseconds 100
        }
        Start-Recorder
    }
    $script:stopping = $true
    Update-AdviceCount
    Stop-CurrentProcesses
    Write-SessionStatus 'arrete'
    Write-Output "Session arrêtée. Conseils : $script:adviceCount ; relances : $script:restartCount"
} catch {
    $message = $_.Exception.Message
    Stop-CurrentProcesses
    try { Write-SessionStatus 'erreur' } catch { }
    [Console]::Error.WriteLine("Erreur lancer_session : $message")
    exit 1
} finally {
    if (-not $script:stopping -and $script:ownedProcesses.Count -gt 0) {
        Stop-CurrentProcesses
    }
    if ($script:instanceMutex) { try { $script:instanceMutex.ReleaseMutex() } catch { } }
}
