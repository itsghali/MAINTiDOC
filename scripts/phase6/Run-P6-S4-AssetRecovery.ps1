[CmdletBinding(DefaultParameterSetName = 'Live')]
param(
    [Parameter(ParameterSetName = 'Live')][switch]$FullSuite,
    [Parameter(Mandatory = $true, ParameterSetName = 'Coexistence')][switch]$CoexistenceOnly,
    [Parameter(Mandatory = $true, ParameterSetName = 'SeriesRehearsal')][switch]$SeriesRehearsal,
    [Parameter(Mandatory = $true, ParameterSetName = 'SeriesBenchmark')][switch]$SeriesBenchmark,
    [Parameter(Mandatory = $true, ParameterSetName = 'ResumeValidation')][switch]$ResumeValidation,
    [Parameter(ParameterSetName = 'ResumeValidation')][switch]$CompareReranking,
    [Parameter(Mandatory = $true, ParameterSetName = 'Preparation')][switch]$PrepareDependencies
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$Python = Join-Path $ProjectRoot '.venv/Scripts/python.exe'
$Runner = Join-Path $PSScriptRoot 'run_s4_asset_recovery.py'
$Arguments = @()
if ($FullSuite) { $Arguments += '--full-suite' }
if ($CoexistenceOnly) { $Arguments += '--coexistence-only' }
if ($PrepareDependencies) { $Arguments += '--prepare-dependencies' }
if ($SeriesRehearsal) { $Arguments += '--series-rehearsal' }
if ($SeriesBenchmark) { $Arguments += '--series-benchmark' }
if ($ResumeValidation) { $Arguments += '--resume-validation' }
if ($CompareReranking) { $Arguments += '--compare-reranking' }

$PreviousPythonPath = [Environment]::GetEnvironmentVariable('PYTHONPATH', 'Process')
$PreviousPythonUtf8 = [Environment]::GetEnvironmentVariable('PYTHONUTF8', 'Process')
Push-Location -LiteralPath $ProjectRoot
try {
    $env:PYTHONPATH = Join-Path $ProjectRoot 'src'
    $env:PYTHONUTF8 = '1'
    & $Python -B -u $Runner @Arguments
    $ExitCode = $LASTEXITCODE
}
finally {
    [Environment]::SetEnvironmentVariable('PYTHONPATH', $PreviousPythonPath, 'Process')
    [Environment]::SetEnvironmentVariable('PYTHONUTF8', $PreviousPythonUtf8, 'Process')
    Pop-Location
}
exit $ExitCode
