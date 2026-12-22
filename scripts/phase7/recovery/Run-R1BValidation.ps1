<#
.SYNOPSIS
  R1-B live authenticated validation (memory admission + startup coordination).
.DESCRIPTION
  Creates an immutable run directory data/phase7/s2/recovery/<RunId>/, writes a
  private BOM-free runtime copy (traces/quality redirected to the run), records a
  memory preflight (measured residency plan), launches serve_s2.py, samples
  system commit + per-process private bytes every 5 s, runs
  frontend/e2e/r1-recovery-live.spec.ts and evaluates with eval_protocol.py.
  Use -PreserveQuota to keep the source runtime's quota policy and ledger.
  Nothing is pushed; the server started here is stopped at the end.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\phase7\recovery\Run-R1BValidation.ps1 `
    -RuntimeEnvFile data\phase5\s4\real-20261220T055310136550Z\private\runtime.json `
    -RunDir data\phase5\s4\real-20261220T055310136550Z
.EXAMPLE
  # Controlled low-memory admission test (real counters, no exhaustion):
  ... -RunId r1b-lowmem-<ts> -CasesFile data\phase7\s2\recovery\manifests\r1b-lowmem-cases-v1.json `
      -Set MAINTIDOC_MEMORY_HEADROOM_GB=8
#>
param(
    [Parameter(Mandatory = $true)][string]$RuntimeEnvFile,
    [Parameter(Mandatory = $true)][string]$RunDir,
    [string]$CasesFile = "data/phase7/s2/recovery/manifests/r1b-live-cases-v1.json",
    [string]$Origin = "http://127.0.0.1:18506",
    [string]$User = "demo-tech-a",
    [string]$RunId = "",
    [string[]]$Set = @(),
    [int]$TurnTimeoutMs = 900000,
    [switch]$PreserveQuota,
    [switch]$R4Live,
    [ValidateSet('baseline','performance','expiry','recovery','photo','low-memory')]
    [string]$R4Scenario
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $RepoRoot
if (-not $RunId) { $RunId = "r1b-live-" + (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ") }
if ($R4Scenario) {
    if (-not $R4Live -or $PreserveQuota -or $RunId -notmatch '^r4-check-[a-z0-9-]+$' -or $Origin -ne 'http://127.0.0.1:18506') {
        throw 'R4 scenarios require a fresh isolated R4 test run on loopback.'
    }
    $env:MAINTIDOC_R4_SCENARIO = $R4Scenario
    $env:MAINTIDOC_R4_PHOTO = Join-Path $RepoRoot 'data/benchmarks/maintenance/photos/5c7d8508b48c793b5329bfbb8f6ad251c5957bd408dc95ca017c6091a6e54576.png'
}
$OutDir = Join-Path $RepoRoot "data\phase7\s2\recovery\$RunId"
if (Test-Path $OutDir) { throw "Immutable run directory already exists: $OutDir" }
New-Item -ItemType Directory -Path (Join-Path $OutDir "traces") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $OutDir "private") -Force | Out-Null

$Py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$Support = "scripts\phase7\recovery\r1b_live_support.py"
$env:PYTHONPATH = "src;scripts\phase1"
$PrivateRuntime = Join-Path $OutDir "private\runtime-r1b.json"
$setArgs = @(); foreach ($item in $Set) { $setArgs += @("--set", $item) }
if ($PreserveQuota) { $setArgs += "--preserve-quota" }
& $Py $Support runtime --source $RuntimeEnvFile --target $PrivateRuntime --run-dir $OutDir @setArgs
if ($LASTEXITCODE -ne 0) { throw "runtime copy failed" }
foreach ($item in $Set) {
    $k, $v = $item.Split("=", 2)
    if ($v) { Set-Item -Path "env:$k" -Value $v }
}

$gitHead = (git rev-parse --short HEAD).Trim()
$meta = [ordered]@{
    run_id = $RunId; captured_at_utc = (Get-Date).ToUniversalTime().ToString("o")
    branch = (git branch --show-current).Trim(); head = $gitHead
    dirty_entries = @((git status --porcelain)).Count; cases_file = $CasesFile; overrides = $Set
    turn_timeout_ms = $TurnTimeoutMs; preserve_quota = $PreserveQuota.IsPresent; r4_live = $R4Live.IsPresent
}
($meta | ConvertTo-Json -Depth 4) | Out-File -FilePath (Join-Path $OutDir "run-meta.json") -Encoding ascii
& $Py $Support preflight --output (Join-Path $OutDir "memory-preflight.json")

$StopFile = Join-Path $OutDir "sampler.stop"
$Sampler = Start-Process -FilePath $Py -ArgumentList @($Support, "sample", "--output", ('"' + (Join-Path $OutDir "memory-timeline.jsonl") + '"'), "--stop-file", ('"' + $StopFile + '"'), "--interval", "5") -WorkingDirectory $RepoRoot -PassThru -WindowStyle Hidden -RedirectStandardError (Join-Path $OutDir 'sampler.stderr.log')

$ServerProc = $null
try {
    # Windows PowerShell 5.1 needs a retained handle to read ExitCode after WaitForExit.
    if ($R4Scenario) { $null = $Sampler.Handle }
    $env:MAINTIDOC_OBSERVABILITY_MODE = "local"
    $env:MAINTIDOC_OBSERVABILITY_DIR = (Join-Path $OutDir "traces")
    $startWait = Get-Date
    $launcher = if ($R4Scenario) { 'scripts/phase7/recovery/r4_serve.py' } else { 'scripts/phase5/serve_s2.py' }
    $ServerProc = Start-Process -FilePath $Py -ArgumentList @($launcher, "--runtime", ('"' + $PrivateRuntime + '"')) `
        -WorkingDirectory $RepoRoot -RedirectStandardOutput (Join-Path $OutDir "server.stdout.log") `
        -RedirectStandardError (Join-Path $OutDir "server.stderr.log") -PassThru -WindowStyle Hidden
    if ($R4Scenario) { $null = $ServerProc.Handle }
    $ready = $false
    while (((Get-Date) - $startWait).TotalSeconds -lt 120) {
        if ($ServerProc.HasExited) { throw "serve_s2.py exited early with code $($ServerProc.ExitCode)" }
        if ($R4Scenario -and -not (Test-Path -LiteralPath (Join-Path $OutDir 'listening'))) {
            Start-Sleep -Milliseconds 500
            continue
        }
        try {
            $r = Invoke-WebRequest -Uri "$Origin/" -UseBasicParsing -TimeoutSec 2
            if ($r.StatusCode -eq 200) { $ready = $true; break }
        } catch { Start-Sleep -Milliseconds 500 }
    }
    if (-not $ready) { throw "Server not reachable at $Origin within 120 s" }
    "server_reachable_s={0:N2} pid={1}" -f ((Get-Date) - $startWait).TotalSeconds, $ServerProc.Id |
        Out-File -FilePath (Join-Path $OutDir "server-start.txt") -Encoding ascii

    if (-not $env:PLAYWRIGHT_CHROMIUM_EXECUTABLE) {
        $autoExe = Get-ChildItem "$env:LOCALAPPDATA\ms-playwright\chromium_headless_shell-*\chrome-headless-shell-win64\chrome-headless-shell.exe" -ErrorAction SilentlyContinue |
            Sort-Object FullName -Descending | Select-Object -First 1
        if ($autoExe) { $env:PLAYWRIGHT_CHROMIUM_EXECUTABLE = $autoExe.FullName }
    }
    $env:MAINTIDOC_R1_LIVE = "1"
    $env:MAINTIDOC_R4_LIVE = $(if ($R4Live) { "1" } else { "0" })
    $env:MAINTIDOC_SMOKE_ORIGIN = $Origin
    $env:MAINTIDOC_SMOKE_RUN_DIR = (Resolve-Path $RunDir).Path
    $env:MAINTIDOC_SMOKE_USER = $User
    $env:MAINTIDOC_R1_CASES = (Resolve-Path $CasesFile).Path
    $env:MAINTIDOC_SMOKE_REPORT = (Join-Path $OutDir "browser-capture.json")
    $env:MAINTIDOC_R1_TURN_TIMEOUT_MS = "$TurnTimeoutMs"
    Push-Location (Join-Path $RepoRoot "frontend")
    # node writes harmless warnings to stderr; under 'Stop' PowerShell 5.1 turns them into a
    # terminating NativeCommandError (first R1-B run: post-processing skipped). Use Continue here.
    $previousPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        if ($R4Live) {
            $playwright = Join-Path $RepoRoot "frontend\node_modules\.bin\playwright.cmd"
            if (-not (Test-Path -LiteralPath $playwright)) { throw "Local Playwright installation required; no download attempted" }
            $log = Join-Path $OutDir "playwright.log"
            & $playwright test e2e/r1-recovery-live.spec.ts --reporter=list 2>&1 | ForEach-Object {
                Add-Content -LiteralPath $log -Value "$_" -Encoding UTF8
                if ("$_" -match '^\[R4\] ') { Write-Host "$_" }
            }
            $browserExit = $LASTEXITCODE
            $browserExit | Out-File -FilePath (Join-Path $OutDir "playwright-exit-code.txt") -Encoding ascii
        } else {
        cmd /c "npx playwright test e2e/r1-recovery-live.spec.ts --reporter=list > `"$(Join-Path $OutDir 'playwright.log')`" 2>&1"
        }
    } finally { $ErrorActionPreference = $previousPreference; Pop-Location }
}
finally {
    if ($R4Scenario -and $ServerProc -and -not $ServerProc.HasExited) {
        New-Item -ItemType File -Path (Join-Path $OutDir 'stop.request') | Out-Null
        if (-not $ServerProc.WaitForExit(120000)) {
            Write-Warning 'Graceful shutdown timed out. Stop qualification and review owned processes.'
        }
    }
    if (-not $R4Scenario -and $ServerProc -and -not $ServerProc.HasExited) {
        # R10: the venv python.exe is a shim, so serve_s2, its model workers and the
        # project Ollama (ollama.exe -> llama-server.exe) are grandchildren or deeper.
        # Collect the whole tree we started BEFORE stopping anything, then stop it.
        $all = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue)
        $tree = @($ServerProc.Id); $frontier = @($ServerProc.Id)
        while ($frontier.Count -gt 0) {
            $next = @($all | Where-Object { $frontier -contains $_.ParentProcessId } | ForEach-Object { [int]$_.ProcessId })
            $next = @($next | Where-Object { $tree -notcontains $_ })
            $tree += $next; $frontier = $next
        }
        [array]::Reverse($tree)
        foreach ($procId in $tree) { Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue }
        "stopped_tree=" + ($tree -join ',') | Out-File -FilePath (Join-Path $OutDir 'stopped-processes.txt') -Encoding ascii
    }
    Start-Sleep -Seconds 6
    New-Item -ItemType File -Path $StopFile -Force | Out-Null
    try { $Sampler.WaitForExit(30000) | Out-Null } catch {}
}

if ($R4Scenario) {
    $receipt = Join-Path $OutDir 'graceful-stop.json'
    $state = [ordered]@{
        launcher_pid = $ServerProc.Id
        server_exited = $ServerProc.HasExited
        server_exit_code = $(if ($ServerProc.HasExited) { $ServerProc.ExitCode })
        stop_receipt = Test-Path -LiteralPath $receipt
        sampler_exited = $Sampler.HasExited
        sampler_exit_code = $(if ($Sampler.HasExited) { $Sampler.ExitCode })
    }
    $state | ConvertTo-Json | Out-File -FilePath (Join-Path $OutDir 'process-exit.json') -Encoding ascii
    if (-not $state.server_exited -or $state.server_exit_code -ne 0 -or -not $state.stop_receipt) {
        throw "Unconfirmed server shutdown. See $OutDir/process-exit.json and server.stderr.log. No automatic restart."
    }
    $stop = Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
    if ($stop.workers_exited -ne $true -or $stop.qwen_unload_acknowledged -ne $true) {
        throw "Worker or Ollama release unconfirmed. See $receipt. No automatic restart."
    }
    if (-not $state.sampler_exited -or $state.sampler_exit_code -ne 0) {
        Write-Warning "Memory sampler incomplete. See $OutDir/sampler.stderr.log"
    }
}
$combined = Join-Path $OutDir "combined-traces.jsonl"
& $Py -c "import sys,pathlib; d=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); out.write_text(''.join(p.read_text(encoding='utf-8-sig') for p in sorted(d.glob('traces-*.jsonl'))), encoding='utf-8')" (Join-Path $OutDir "traces") $combined
$env:PYTHONPATH = "src"
$evalArgs = @("scripts\phase7\recovery\eval_protocol.py", "--report", (Join-Path $OutDir "browser-capture.json"),
    "--cases", (Resolve-Path $CasesFile).Path, "--output", (Join-Path $OutDir "evaluation.json"))
if ((Test-Path $combined) -and ((Get-Item $combined).Length -gt 0)) { $evalArgs += @("--traces", $combined) }
if (Test-Path (Join-Path $OutDir "browser-capture.json")) {
    & $Py @evalArgs
    & $Py scripts\phase7\recovery\r1b_summarize.py $OutDir
}
Write-Host "R1-B/R4 artifacts: $OutDir"
if ($R4Live -and $browserExit -ne 0) { exit $browserExit }
