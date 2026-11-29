# Reconstitue les bases Conselor a partir des paquets data_parts.
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\reassemble_db.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\reassemble_db.ps1 -Dest "D:\tmp\conselor_db"
param(
    [string]$Repo = "",
    [string]$Dest = "",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

function Get-Sha256([string]$Path) {
    return (Get-FileHash -Algorithm SHA256 -Path $Path).Hash.ToLowerInvariant()
}

function Find-RepoRoot([string]$Start) {
    $current = (Resolve-Path $Start).Path
    while ($true) {
        $manifest = Join-Path $current "data_parts\MANIFEST.json"
        if (Test-Path $manifest) { return $current }
        $parent = Split-Path $current -Parent
        if (-not $parent -or $parent -eq $current) {
            throw "MANIFEST.json introuvable a partir de $Start"
        }
        $current = $parent
    }
}

if ([string]::IsNullOrWhiteSpace($Repo)) {
    $Repo = $PSScriptRoot
}
$RepoRoot = Find-RepoRoot $Repo
if ([string]::IsNullOrWhiteSpace($Dest)) {
    $DestRoot = $RepoRoot
} else {
    $DestRoot = (New-Item -ItemType Directory -Force -Path $Dest).FullName
}

$manifestPath = Join-Path $RepoRoot "data_parts\MANIFEST.json"
$manifest = Get-Content -Raw -Encoding UTF8 $manifestPath | ConvertFrom-Json
$tmpDir = Join-Path $DestRoot ".reassemble_tmp"
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$errors = 0

try {
    foreach ($item in $manifest.files) {
        $rel = $item.original_path
        Write-Host "=== $rel ==="
        $partDir = Join-Path $RepoRoot ("data_parts\" + ([IO.Path]::GetDirectoryName($rel.Replace('/', '\'))))
        $archivePath = Join-Path $tmpDir $item.archive_name
        $outStream = [System.IO.File]::Open($archivePath, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write)
        try {
            foreach ($part in $item.parts) {
                $partPath = Join-Path $partDir $part.name
                if (-not (Test-Path $partPath)) { throw "paquet manquant: $partPath" }
                $bytes = [System.IO.File]::ReadAllBytes($partPath)
                $hash = [System.BitConverter]::ToString([System.Security.Cryptography.SHA256]::Create().ComputeHash($bytes)).Replace("-", "").ToLowerInvariant()
                if ($hash -ne $part.sha256) { throw "SHA256 incorrect pour $partPath" }
                if ($bytes.Length -ne $part.bytes) { throw "taille incorrecte pour $partPath" }
                $outStream.Write($bytes, 0, $bytes.Length)
            }
        } finally {
            $outStream.Dispose()
        }
        $archHash = Get-Sha256 $archivePath
        if ($archHash -ne $item.archive_sha256) {
            Write-Host "  ERREUR SHA256 de l'archive"
            $errors++
            continue
        }
        Write-Host "  archive SHA256 ok"

        $outPath = Join-Path $DestRoot ($rel.Replace('/', '\'))
        $outParent = Split-Path $outPath -Parent
        New-Item -ItemType Directory -Force -Path $outParent | Out-Null
        if (Test-Path $outPath) { Remove-Item -Force $outPath }
        Expand-Archive -LiteralPath $archivePath -DestinationPath $outParent -Force
        $expected = Join-Path $outParent ([IO.Path]::GetFileName($rel))
        if (-not (Test-Path $expected)) {
            Write-Host "  ERREUR: fichier absent apres decompression: $expected"
            $errors++
            continue
        }
        if ($expected -ne $outPath) {
            Move-Item -Force $expected $outPath
        }
        $snapHash = Get-Sha256 $outPath
        if ($snapHash -ne $item.snapshot_sha256) {
            Write-Host "  ERREUR SHA256 de la base"
            $errors++
            continue
        }
        Write-Host "  base SHA256 ok ($((Get-Item $outPath).Length) octets)"
    }
} finally {
    if (Test-Path $tmpDir) { Remove-Item -Recurse -Force $tmpDir }
}

if ($errors -gt 0) {
    Write-Host "ECHEC: $errors erreur(s)"
    exit 1
}
Write-Host "OK: toutes les bases ont ete reconstituees et verifiees (SHA256)."
Write-Host "Pour PRAGMA quick_check, lancer: py -3.11 .\reassemble_db.py --dest `"$DestRoot`""
exit 0
