<#
.SYNOPSIS
    Read-only backup of docs/, data/, MAINTiDOC Docker volumes, and the configured model root (MAINTIDOC_MODEL_ROOT / maintidoc.config) to a second drive with SHA-256 verification.
.DESCRIPTION
    Backs up in strict order:
      1. docs/
      2. data/
      3. Docker volumes (stopping running MAINTiDOC Compose projects first and restarting them in finally{})
      4. Model root (skipped when -SkipModels is specified)

    Checks total estimated source size against destination free space before copying, lists discovered Docker
    volumes for interactive confirmation (unless -Force), supports -WhatIf and -DryRun, verifies every copied
    file with source vs. destination SHA-256, and restore-verifies one exported Docker volume archive into a
    temporary volume (comparing file counts, then removing the temporary volume). Never runs chkdsk.
.EXAMPLE
    .\scripts\ops\Backup-LocalState.ps1 -DestinationDrive E: -DryRun
.EXAMPLE
    .\scripts\ops\Backup-LocalState.ps1 -DestinationDrive E: -SkipModels
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z]:$')]
    [string]$DestinationDrive,

    # Empty: resolved like the Python workers (MAINTIDOC_MODEL_ROOT, else maintidoc.config).
    [string]$ModelsPath = '',

    [string[]]$DockerVolumes = @(),

    [switch]$IncludeLegacyMaintidocVolumes,

    [switch]$SkipModels,

    # data/**/private holds live keys, credentials, web sessions, photos and ticket drafts. Their retention is one
    # hour (P5-S5), so a backup leaves them out unless this switch is given.
    [switch]$IncludePrivateRuntime,

    [switch]$DryRun,

    [switch]$Force,

    [string]$Stamp = ([DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ'))
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($DestinationDrive.ToUpperInvariant() -in @('C:', 'D:')) {
    throw "DestinationDrive must be a separate healthy drive, not C: or D:."
}

$driveLetter = $DestinationDrive.Substring(0, 1).ToUpperInvariant()
$driveRoot = "$DestinationDrive\"
if (-not (Test-Path -LiteralPath $driveRoot)) {
    throw "Destination drive '$driveRoot' is not mounted."
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ([string]::IsNullOrWhiteSpace($ModelsPath)) {
    . (Join-Path $PSScriptRoot 'Resolve-ModelRoot.ps1')
    $ModelsPath = Resolve-MaintidocModelRoot -RepoRoot $repoRoot
}
$backupRoot = Join-Path $driveRoot "MAINTiDOC-Backup-$Stamp"
$isSimulation = [bool]($DryRun -or $WhatIfPreference)

function Get-DirectoryBytes {
    param([Parameter(Mandatory = $true)][string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return [int64]0 }
    $sum = (Get-ChildItem -LiteralPath $Path -Recurse -File -ErrorAction SilentlyContinue |
            Measure-Object -Property Length -Sum).Sum
    if ($null -eq $sum) { return [int64]0 }
    return [int64]$sum
}

function Format-GiB {
    param([int64]$Bytes)
    return [math]::Round($Bytes / 1GB, 3)
}

function Copy-AndVerifyTree {
    param(
        [Parameter(Mandatory = $true)][string]$SourceDir,
        [Parameter(Mandatory = $true)][string]$DestDir,
        [Parameter(Mandatory = $true)][string]$ManifestPath,
        [string[]]$ExcludeDirs = @()
    )

    if (-not (Test-Path -LiteralPath $SourceDir)) {
        Write-Warning "Source directory not found, skipping: $SourceDir"
        return [pscustomobject]@{ source = $SourceDir; status = 'MISSING'; files = 0; mismatches = 0 }
    }

    if ($isSimulation) {
        Write-Host "[DRY-RUN] Would copy '$SourceDir' -> '$DestDir' and verify SHA-256 -> '$ManifestPath'"
        return [pscustomobject]@{ source = $SourceDir; dest = $DestDir; status = 'DRY_RUN'; files = 0; mismatches = 0 }
    }

    New-Item -ItemType Directory -Force -Path $DestDir | Out-Null
    Write-Host "Copying $SourceDir -> $DestDir ..."
    $roboArgs = @($SourceDir, $DestDir, '/E', '/COPY:DAT', '/R:2', '/W:2', '/NP', '/NFL', '/NDL')
    if ($ExcludeDirs.Count -gt 0) { $roboArgs += '/XD'; $roboArgs += $ExcludeDirs }
    & robocopy @roboArgs | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed for '$SourceDir' with exit code $LASTEXITCODE."
    }

    Write-Host "Verifying SHA-256 hashes for $SourceDir ..."
    $sourceRootResolved = (Resolve-Path -LiteralPath $SourceDir).Path.TrimEnd('\')
    $srcFiles = @(Get-ChildItem -LiteralPath $sourceRootResolved -Recurse -File | Where-Object {
            $folders = @((Split-Path -Parent $_.FullName.Substring($sourceRootResolved.Length).TrimStart('\')) -split '\\')
            -not @($folders | Where-Object { $ExcludeDirs -contains $_ }).Count
        })
    $rows = New-Object System.Collections.Generic.List[string]
    $rows.Add("relative_path`tsize_bytes`tsource_sha256`tdest_sha256`tstatus")
    $mismatches = 0

    foreach ($file in $srcFiles) {
        $rel = $file.FullName.Substring($sourceRootResolved.Length).TrimStart('\')
        $destFile = Join-Path $DestDir $rel
        $srcHash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        if (-not (Test-Path -LiteralPath $destFile)) {
            $mismatches++
            $rows.Add("$rel`t$($file.Length)`t$srcHash`tMISSING`tMISMATCH")
            continue
        }
        $dstHash = (Get-FileHash -LiteralPath $destFile -Algorithm SHA256).Hash.ToLowerInvariant()
        $status = if ($srcHash -eq $dstHash) { 'OK' } else { $mismatches++; 'MISMATCH' }
        $rows.Add("$rel`t$($file.Length)`t$srcHash`t$dstHash`t$status")
    }

    $rows | Set-Content -LiteralPath $ManifestPath -Encoding UTF8
    if ($mismatches -gt 0) {
        throw "SHA-256 verification detected $mismatches mismatch(es) for '$SourceDir'. See $ManifestPath"
    }

    return [pscustomobject]@{
        source     = $SourceDir
        dest       = $DestDir
        manifest   = $ManifestPath
        status     = 'VERIFIED'
        files      = $srcFiles.Count
        mismatches = 0
    }
}

# --- Discover Docker volumes & running MAINTiDOC Compose stacks ---
if ($DockerVolumes.Count -eq 0) {
    $allVols = @(& docker volume ls --format '{{.Name}}' 2>$null)
    if ($LASTEXITCODE -ne 0) {
        throw "Docker is not reachable. Start Docker Desktop before running backup."
    }
    if ($IncludeLegacyMaintidocVolumes) {
        $DockerVolumes = @($allVols | Where-Object { $_ -match '^(maintidoc|keycloak)' })
    } else {
        $DockerVolumes = @($allVols | Where-Object {
            $_ -match '^(maintidoc-p6s4-qualification|maintidoc-ui-local|maintidoc_postgres|maintidoc_qdrant|maintidoc-p3-s3|maintidoc-p2|maintidoc-s1|.*keycloak)'
        })
    }
}

$composeRaw = & docker compose ls -a --format json 2>$null
$runningMaintidocProjects = @()
if ($LASTEXITCODE -eq 0 -and $composeRaw) {
    $composeProjects = @($composeRaw | ConvertFrom-Json)
    $runningMaintidocProjects = @(
        $composeProjects | Where-Object {
            ($_.ConfigFiles -like "*$repoRoot*" -or $_.Name -like 'maintidoc*') -and
            ($_.Status -match 'running')
        } | ForEach-Object { $_.Name }
    )
}

# --- Measure sizes and check destination free space before copying ---
$docsDir = Join-Path $repoRoot 'docs'
$dataDir = Join-Path $repoRoot 'data'
$docsBytes = Get-DirectoryBytes -Path $docsDir
$dataBytes = Get-DirectoryBytes -Path $dataDir
$modelsBytes = if ($SkipModels) { [int64]0 } else { Get-DirectoryBytes -Path $ModelsPath }

$volSizes = @{}
$volTotalBytes = [int64]0
foreach ($vol in $DockerVolumes) {
    $duOut = & docker run --rm -v "${vol}:/source:ro" alpine:3.20 du -sb /source 2>$null
    if ($LASTEXITCODE -eq 0 -and $duOut -match '^(\d+)') {
        $sz = [int64]$Matches[1]
    } else {
        $sz = [int64]0
    }
    $volSizes[$vol] = $sz
    $volTotalBytes += $sz
}

$rawRequiredBytes = $docsBytes + $dataBytes + $volTotalBytes + $modelsBytes
$requiredWithMargin = [int64][math]::Ceiling($rawRequiredBytes * 1.10)
$destFreeBytes = [int64](Get-PSDrive -Name $driveLetter).Free

Write-Host "=== Backup Pre-flight Size Check (10% safety margin) ==="
Write-Host ("  1. docs/          : {0,8} GiB ({1})" -f (Format-GiB $docsBytes), $docsDir)
Write-Host ("  2. data/          : {0,8} GiB ({1})" -f (Format-GiB $dataBytes), $dataDir)
Write-Host ("  3. Docker volumes : {0,8} GiB ({1} volume(s))" -f (Format-GiB $volTotalBytes), $DockerVolumes.Count)
if ($SkipModels) {
    Write-Host "  4. Model root    :  SKIPPED (-SkipModels)"
} else {
    Write-Host ("  4. Model root    : {0,8} GiB ({1})" -f (Format-GiB $modelsBytes), $ModelsPath)
}
Write-Host ("  Total + 10% margin: {0,8} GiB" -f (Format-GiB $requiredWithMargin))
Write-Host ("  Free on {0}       : {1,8} GiB" -f $DestinationDrive, (Format-GiB $destFreeBytes))

if ($destFreeBytes -lt $requiredWithMargin) {
    throw "Insufficient free space on $DestinationDrive ($(Format-GiB $destFreeBytes) GiB free, $(Format-GiB $requiredWithMargin) GiB required with 10% margin)."
}

Write-Host "`nDiscovered Docker volumes ($($DockerVolumes.Count)):"
foreach ($vol in $DockerVolumes) {
    Write-Host ("  - {0} (~{1} MiB)" -f $vol, [math]::Round($volSizes[$vol] / 1MB, 2))
}
Write-Host "Running MAINTiDOC Compose stacks to pause during volume export: $(if ($runningMaintidocProjects.Count -gt 0) { $runningMaintidocProjects -join ', ' } else { '(none)' })"

if ($isSimulation) {
    Write-Host "`n[DRY-RUN] Backup target would be: $backupRoot"
} elseif (-not $Force) {
    $answer = Read-Host "Proceed with backup to '$backupRoot'? Type YES to continue"
    if ($answer -cne 'YES') {
        Write-Host "Backup cancelled by user."
        return
    }
}

if (-not $isSimulation) {
    New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
}

$results = [ordered]@{
    timestamp_utc   = $Stamp
    repo_root       = $repoRoot
    backup_root     = $backupRoot
    skip_models     = [bool]$SkipModels
    dry_run         = $isSimulation
    stopped_stacks  = $runningMaintidocProjects
    trees           = @()
    volumes         = @()
    restore_check   = $null
}

# 1. docs/
$results.trees += Copy-AndVerifyTree -SourceDir $docsDir -DestDir (Join-Path $backupRoot 'docs') -ManifestPath (Join-Path $backupRoot 'docs-sha256.tsv')

# 2. data/
$privateDirs = if ($IncludePrivateRuntime) { @() } else { @('private') }
if (-not $IncludePrivateRuntime) {
    Write-Host "Leaving out every 'private' folder under data/ (keys, credentials, sessions). Use -IncludePrivateRuntime to copy them."
}
$results.trees += Copy-AndVerifyTree -SourceDir $dataDir -DestDir (Join-Path $backupRoot 'data') -ManifestPath (Join-Path $backupRoot 'data-sha256.tsv') -ExcludeDirs $privateDirs

# 3. Docker volumes (stop running MAINTiDOC Compose stacks before export, always restart in finally)
$volOutDir = Join-Path $backupRoot 'docker-volumes'
if ($isSimulation) {
    Write-Host "[DRY-RUN] Would stop Compose projects ($($runningMaintidocProjects -join ', ')), export $($DockerVolumes.Count) volume(s) to '$volOutDir', restore-verify one archive into a temp volume, and restart stopped projects."
} else {
    New-Item -ItemType Directory -Force -Path $volOutDir | Out-Null
    $volRows = New-Object System.Collections.Generic.List[string]
    $volRows.Add("volume_name`tarchive_file`tsize_bytes`tfile_count`tsha256`tarchive_test")
    $stoppedProjects = @()

    try {
        foreach ($proj in $runningMaintidocProjects) {
            Write-Host "Stopping MAINTiDOC Compose stack '$proj' ..."
            & docker compose -p $proj stop
            if ($LASTEXITCODE -ne 0) {
                throw "Failed to stop Docker Compose project '$proj'."
            }
            $stoppedProjects += $proj
        }

        foreach ($vol in $DockerVolumes) {
            Write-Host "Exporting Docker volume '$vol' ..."
            $archiveName = "$vol.tar.gz"
            $archivePath = Join-Path $volOutDir $archiveName
            $srcCount = [int](& docker run --rm -v "${vol}:/source:ro" alpine:3.20 sh -c "find /source -type f | wc -l")
            & docker run --rm -v "${vol}:/source:ro" -v "${volOutDir}:/backup" alpine:3.20 tar -czf "/backup/$archiveName" -C /source .
            if ($LASTEXITCODE -ne 0) {
                throw "Failed to export Docker volume '$vol'."
            }
            & docker run --rm -v "${volOutDir}:/backup:ro" alpine:3.20 sh -c "gzip -t '/backup/$archiveName' && tar -tzf '/backup/$archiveName' >/dev/null"
            if ($LASTEXITCODE -ne 0) {
                throw "Archive integrity check failed for '$archiveName'."
            }
            $item = Get-Item -LiteralPath $archivePath
            $hash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
            $volRows.Add("$vol`t$archiveName`t$($item.Length)`t$srcCount`t$hash`tOK")
            $results.volumes += [pscustomobject]@{
                volume     = $vol
                archive    = $archivePath
                bytes      = $item.Length
                file_count = $srcCount
                sha256     = $hash
                status     = 'VERIFIED'
            }
        }

        $volManifest = Join-Path $backupRoot 'docker-volumes-sha256.tsv'
        $volRows | Set-Content -LiteralPath $volManifest -Encoding UTF8

        # Restore-test one volume archive into a temporary volume and compare file counts
        if ($results.volumes.Count -gt 0) {
            $sample = $results.volumes | Where-Object { $_.file_count -gt 0 } | Select-Object -First 1
            if ($null -eq $sample) { $sample = $results.volumes[0] }
            $tempVol = "maintidoc-backup-verify-$($Stamp.ToLowerInvariant())"
            $sampleArchiveName = Split-Path -Leaf $sample.archive
            Write-Host "Restore-verifying '$sampleArchiveName' into temporary volume '$tempVol' ..."
            try {
                & docker volume create $tempVol | Out-Null
                if ($LASTEXITCODE -ne 0) { throw "Failed to create temporary volume '$tempVol'." }
                & docker run --rm -v "${tempVol}:/restore" -v "${volOutDir}:/backup:ro" alpine:3.20 tar -xzf "/backup/$sampleArchiveName" -C /restore
                if ($LASTEXITCODE -ne 0) { throw "Failed to restore '$sampleArchiveName' into '$tempVol'." }
                $restoredCount = [int](& docker run --rm -v "${tempVol}:/restore:ro" alpine:3.20 sh -c "find /restore -type f | wc -l")
                if ($restoredCount -ne $sample.file_count) {
                    throw "Restore file count mismatch for '$($sample.volume)': expected $($sample.file_count), restored $restoredCount."
                }
                $results.restore_check = [pscustomobject]@{
                    volume         = $sample.volume
                    expected_files = $sample.file_count
                    restored_files = $restoredCount
                    status         = 'PASS'
                }
            } finally {
                & docker volume rm -f $tempVol | Out-Null
            }
        }
    } finally {
        foreach ($proj in $stoppedProjects) {
            Write-Host "Restarting MAINTiDOC Compose stack '$proj' ..."
            & docker compose -p $proj start
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "Failed to restart Docker Compose project '$proj'. Check 'docker compose -p $proj ps'."
            }
        }
    }
}

# 4. Model root (unless -SkipModels)
if (-not $SkipModels) {
    $results.trees += Copy-AndVerifyTree -SourceDir $ModelsPath -DestDir (Join-Path $backupRoot 'models') -ManifestPath (Join-Path $backupRoot 'models-sha256.tsv')
}

if (-not $isSimulation) {
    $summaryPath = Join-Path $backupRoot 'backup-manifest.json'
    $results | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $summaryPath -Encoding UTF8
    $summaryHash = (Get-FileHash -LiteralPath $summaryPath -Algorithm SHA256).Hash.ToLowerInvariant()
    "$summaryHash  backup-manifest.json" | Set-Content -LiteralPath (Join-Path $backupRoot 'backup-manifest.sha256') -Encoding UTF8
    Write-Host "`nBackup completed and SHA-256 verified at: $backupRoot"
    Write-Host "Manifest SHA-256: $summaryHash"
}
