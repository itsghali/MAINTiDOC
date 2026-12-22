# Run from the repository in the owner's local PowerShell session.
[CmdletBinding()]
param(
    [ValidateSet('baseline','performance','recovery','photo','low-memory','expiry')]
    [string[]]$Scenarios = @('baseline','performance','recovery','photo','low-memory','expiry'),
    [ValidatePattern('^r4-check-[0-9]{8}T[0-9]{6}Z$')]
    [string]$TimingBaseline,
    [switch]$PlanOnly
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
. (Join-Path $root 'scripts/ops/Resolve-ModelRoot.ps1')
$modelRoot = Resolve-MaintidocModelRoot -RepoRoot $root
$python = Join-Path $root '.venv/Scripts/python.exe'
$checks = Join-Path $PSScriptRoot 'r4_checks.py'
$runner = Join-Path $PSScriptRoot 'Run-R1BValidation.ps1'
$evidence = Join-Path $root 'data/phase7/s2/recovery'
$source = Join-Path $evidence 'r3-r3-matched-20261221T013800Z/private/runtime.json'
$fixture = Join-Path $root 'data/phase5/s4/real-20261220T055310136550Z'
$tag = 'r4-check-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$plan = Join-Path $evidence $tag
$originalEnv = @{}
Get-ChildItem Env: | Where-Object { $_.Name -match '^(MAINTIDOC_|PYTHONPATH$|PLAYWRIGHT_CHROMIUM_EXECUTABLE$)' } | ForEach-Object {
    $originalEnv[$_.Name] = $_.Value
}
Push-Location $root
try {
    $planArgs = @()
    if ($TimingBaseline) {
        if ('performance' -notin $Scenarios) { throw 'A timing baseline requires the performance scenario.' }
        $Scenarios = @($Scenarios | Where-Object { $_ -ne 'baseline' })
        $planArgs = @('--timing-baseline', $TimingBaseline)
    }
    & $python $checks plan $plan @planArgs
    if ($LASTEXITCODE -ne 0) { throw 'Unable to freeze test inputs' }
    Write-Host "R4 plan saved in $plan"
    if ($PlanOnly) { return }
    foreach ($file in @($source, (Join-Path $fixture 'private/credentials.json'),
        (Join-Path $root 'frontend/node_modules/.bin/playwright.cmd'),
        (Join-Path $modelRoot 'embeddings/bge-m3/model.safetensors'),
        (Join-Path $modelRoot 'huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e/model.safetensors'))) {
        $null = Get-Item -LiteralPath $file -ErrorAction Stop
    }
    if ((Get-Content $source -Raw | ConvertFrom-Json).MAINTIDOC_WEB_ORIGIN -ne 'http://127.0.0.1:18506') {
        throw 'Unexpected isolated test origin'
    }
    $failed = @()
    $serverIds = @()
    $results = @()
    foreach ($scenario in $Scenarios) {
        $id = "$tag-$scenario"
        $dir = Join-Path $evidence $id
        $mode = if ($scenario -eq 'performance') { 'performance' } else { 'default' }
        $settings = @('MAINTIDOC_CPU_THREADS=4','MAINTIDOC_CPU_INTEROP_THREADS=1',
            'MAINTIDOC_RERANK_BATCH_SIZE=4','MAINTIDOC_CPU_IDLE_SECONDS=1800',
            'MAINTIDOC_OLLAMA_KEEP_ALIVE=30m','MAINTIDOC_MEMORY_ADMISSION=measured',
            'MAINTIDOC_STARTUP_PREWARM=1',"MAINTIDOC_CPU_SCHEDULING=$mode")
        if ($scenario -eq 'low-memory') {
            $settings += "MAINTIDOC_MEMORY_COSTS_FILE=$plan/refusal-costs.json"
        }
        Write-Host "[$(Get-Date -Format HH:mm:ss)] Starting $scenario (owned server, $mode scheduling)"
        if ($scenario -in @('baseline','performance')) { Write-Host 'Includes an intentional 5-minute idle interval.' }
        if ($scenario -eq 'expiry') { Write-Host 'Includes an intentional 30-minute, 10-second idle interval.' }
        # Restore run-specific costs and policy before launching the next server.
        $exit = & {
            $settingsForRun = $settings
            try {
                & $runner -RuntimeEnvFile $source -RunDir $fixture -Origin 'http://127.0.0.1:18506' -RunId $id -R4Live -R4Scenario $scenario -CasesFile "$plan/$scenario.json" -Set $settingsForRun | Out-Host
                $LASTEXITCODE
            } finally {
                foreach ($key in @('MAINTIDOC_MEMORY_COSTS_FILE','MAINTIDOC_CPU_SCHEDULING')) {
                    [Environment]::SetEnvironmentVariable($key, $originalEnv[$key], 'Process')
                }
            }
        }
        if (-not (Test-Path -LiteralPath "$dir/graceful-stop.json")) { throw "Shutdown unconfirmed in $dir" }
        $serverIds += (Get-Content "$dir/graceful-stop.json" -Raw | ConvertFrom-Json).server_pid
        & $python $checks verify $dir --scenario $scenario
        if ($LASTEXITCODE -ne 0 -or $exit -ne 0) { $failed += $scenario }
        $results += $scenario
        if ($scenario -eq 'performance' -and ($TimingBaseline -or 'baseline' -in $results) -and $failed.Count -eq 0) {
            & $python $checks compare $plan
            if ($LASTEXITCODE -ne 0) { $failed += 'matched-comparison' }
        }
        if ($failed.Count -gt 0 -and $scenario -eq 'baseline') { break }
    }
    Write-Host "Evidence prefix: $tag"
    if ($failed.Count) { throw "Review required for $($failed -join ', ')" }
    if (($serverIds | Sort-Object -Unique).Count -ne $results.Count) { throw 'Check server PID reuse before confirming restart.' }
    Write-Host "Completed $($results.Count) isolated R4 scenario(s). Review the run evidence before acceptance."
} finally {
    Get-ChildItem Env: | Where-Object { $_.Name -match '^(MAINTIDOC_|PYTHONPATH$|PLAYWRIGHT_CHROMIUM_EXECUTABLE$)' } | ForEach-Object {
        if (-not $originalEnv.ContainsKey($_.Name)) {
            [Environment]::SetEnvironmentVariable($_.Name, $null, 'Process')
        }
    }
    foreach ($key in $originalEnv.Keys) { [Environment]::SetEnvironmentVariable($key, $originalEnv[$key], 'Process') }
    Pop-Location
}
