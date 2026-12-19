<#
.SYNOPSIS
  One-shot MinIO Docker volume ownership migration (0:0 -> 1000:1000) for R-07.

.DESCRIPTION
  Defaults to DRY-RUN (read-only inspection only).
  Will NEVER execute chown unless BOTH -Execute AND -BackupConfirmed are supplied.
#>
[CmdletBinding()]
param(
    [string[]]$Volumes,
    [switch]$Execute,
    [switch]$BackupConfirmed
)

$ErrorActionPreference = 'Stop'

if ($Execute -and -not $BackupConfirmed) {
    throw 'Refusing to run chown: confirm backup is complete by passing -BackupConfirmed alongside -Execute.'
}

if (-not $Volumes -or $Volumes.Count -eq 0) {
    $Volumes = @(docker volume ls --format '{{.Name}}' | Where-Object { $_ -match '^maintidoc.*objects$' } | Sort-Object)
}

if ($Volumes.Count -eq 0) {
    Write-Output 'No matching MinIO objects volumes found.'
    exit 0
}

$mode = if ($Execute) { 'EXECUTE' } else { 'DRY-RUN' }
Write-Output "Mode: $mode | Volumes: $($Volumes.Count) | Target UID:GID: 1000:1000"

foreach ($vol in $Volumes) {
    $stat = docker run --rm -v "${vol}:/data:ro" alpine stat -c '%u:%g %a %n' /data 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Output "[WARN] $vol -> inspect failed: $stat"
        continue
    }
    if (-not $Execute) {
        Write-Output "[DRY-RUN] $vol | current: $stat | would run: docker run --rm -v ${vol}:/data alpine chown -R 1000:1000 /data"
    } else {
        Write-Output "[EXECUTE] $vol | current: $stat | running chown -R 1000:1000 /data"
        docker run --rm -v "${vol}:/data" alpine chown -R 1000:1000 /data
        if ($LASTEXITCODE -ne 0) {
            throw "chown failed for volume $vol"
        }
        $after = docker run --rm -v "${vol}:/data:ro" alpine stat -c '%u:%g %a %n' /data
        Write-Output "[DONE]    $vol | after: $after"
    }
}
