[CmdletBinding()]
param(
    [ValidateRange(1, 5)]
    [int]$Repetitions = 1,
    [switch]$FullSuite
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$EvidenceRoot = (Resolve-Path (Join-Path $ProjectRoot 'data/phase6/s4')).Path
$Launcher = Join-Path $PSScriptRoot 'Run-P6-S4-Pilot.cmd'
$Report = Join-Path $EvidenceRoot ("rt08-live-diagnostics-" +
    [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssffffffZ') + '.json')
$PreviousFlag = [Environment]::GetEnvironmentVariable('MAINTIDOC_CANDIDATE_RETRIEVAL', 'Process')
$PilotExit = $null
$Summary = [ordered]@{
    status = 'NO_PREFLIGHT'
    candidate_retrieval = $true
    qwen_first = ([Environment]::GetEnvironmentVariable('MAINTIDOC_QWEN_FIRST', 'Process') -in @($null, '1'))
    repetitions = $Repetitions
    runs = @()
}

function Invoke-P6DiagnosticRun {
    param([string]$Stage, [string[]]$RunArguments)

    $PreflightPath = $null
    # Capture the native failure code with Windows PowerShell 5.1 stderr behavior.
    $ErrorActionPreference = 'Continue'
    & $Launcher @RunArguments 2>&1 | ForEach-Object {
        $Line = $_.ToString()
        if ($Line -match '^\[P6-S4\] Preflight: (.+)$') {
            $PreflightPath = $Matches[1]
        }
        if ($Line.StartsWith('[P6-S4]')) {
            Write-Host $Line
        }
    }
    $ExitCode = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    $Record = [ordered]@{
        stage = $Stage
        status = 'NO_PREFLIGHT'
        pilot_exit_code = $ExitCode
        readiness = $null
        trials = @()
    }
    if ($PreflightPath) {
        $PreflightPath = (Resolve-Path -LiteralPath $PreflightPath).Path
        $Run = Split-Path -Parent $PreflightPath
        if ((Split-Path -Parent $Run) -ne $EvidenceRoot) {
            throw 'Pilot output was outside the expected evidence directory.'
        }
        $Preflight = Get-Content -LiteralPath $PreflightPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $Record.readiness = $Preflight.readiness
        $Record.status = if ($Preflight.status -eq 'BLOCKED') { 'BLOCKED' } else { 'INCOMPLETE' }
        $Record.run_directory = $Run
        $Record.trials = @(Get-ChildItem -LiteralPath $Run -File -Recurse -Filter 'diagnostics-*.json' |
            ForEach-Object {
                $Trial = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
                $Trial | Add-Member -NotePropertyName trial_folder -NotePropertyValue $_.Directory.Name
                $Trial
            })
        $ReviewPath = Join-Path $Run 'review.json'
        if (Test-Path -LiteralPath $ReviewPath) {
            $Review = Get-Content -LiteralPath $ReviewPath -Raw -Encoding UTF8 | ConvertFrom-Json
            $Record.status = $Review.status
            $Record.latency_summaries = $Review.summaries
        }
    }
    return $Record
}

try {
    [Environment]::SetEnvironmentVariable('MAINTIDOC_CANDIDATE_RETRIEVAL', '1', 'Process')
    if ($FullSuite) {
        $Smoke = Invoke-P6DiagnosticRun -Stage 'lifecycle-smoke' -RunArguments @(
            '--live', '--start-stores', '--lifecycle-smoke')
        $Summary.runs += $Smoke
        $Summary.status = $Smoke.status
        $PilotExit = $Smoke.pilot_exit_code
        if ($PilotExit -eq 0) {
            $Broad = Invoke-P6DiagnosticRun -Stage 'application' -RunArguments @(
                '--live', '--application-repetitions', "$Repetitions")
            $Summary.runs += $Broad
            $Summary.status = $Broad.status
            $PilotExit = $Broad.pilot_exit_code
        }
    } else {
        $Pair = Invoke-P6DiagnosticRun -Stage 'searchline-pair' -RunArguments @(
            '--live', '--start-stores', '--application-repetitions', "$Repetitions",
            '--application-case', 'text-searchline')
        $Summary.runs += $Pair
        $Summary.status = $Pair.status
        $Summary.case = 'text-searchline'
        $Summary.readiness = $Pair.readiness
        $Summary.trials = $Pair.trials
        if ($Pair.Contains('run_directory')) {
            $Summary.run_directory = $Pair.run_directory
        }
        if ($Pair.Contains('latency_summaries')) {
            $Summary.latency_summaries = $Pair.latency_summaries
        }
        $PilotExit = $Pair.pilot_exit_code
    }
}
finally {
    [Environment]::SetEnvironmentVariable('MAINTIDOC_CANDIDATE_RETRIEVAL', $PreviousFlag, 'Process')
    $Summary.pilot_exit_code = $PilotExit
    $Json = ConvertTo-Json -InputObject $Summary -Depth 16
    $Stream = [IO.File]::Open($Report, [IO.FileMode]::CreateNew)
    try {
        $Bytes = [Text.UTF8Encoding]::new($false).GetBytes($Json)
        $Stream.Write($Bytes, 0, $Bytes.Length)
    }
    finally {
        $Stream.Dispose()
    }
    Write-Host "[P6-S4] Consolidated diagnostics: $Report"
}
if ($null -eq $PilotExit) { exit 1 }
exit $PilotExit
