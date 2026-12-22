<#
.SYNOPSIS
  Reproducible R1 Recovery live authenticated baseline runner.
.DESCRIPTION
  Creates an immutable directory under data/phase7/s2/recovery/<run_id>/,
  snapshots environment & runtime identity, optionally launches serve_s2.py
  against an existing private runtime JSON, runs frontend/e2e/r1-recovery-live.spec.ts,
  and evaluates results separately for Smoke (A), Correctness (B), and Performance (C).
#>
param(
    [Parameter(Mandatory = $false)]
    [string]$RunDir = "",
    [Parameter(Mandatory = $false)]
    [string]$RuntimeEnvFile = "",
    [Parameter(Mandatory = $false)]
    [string]$CasesFile = "data/phase7/s2/recovery/manifests/r1-representative-cases-v1.json",
    [Parameter(Mandatory = $false)]
    [string]$Origin = "http://127.0.0.1:18506",
    [Parameter(Mandatory = $false)]
    [string]$User = "demo-tech-a",
    [Parameter(Mandatory = $false)]
    [string]$RunId = "",
    [Parameter(Mandatory = $false)]
    [switch]$ServerAlreadyRunning,
    [Parameter(Mandatory = $false)]
    [string]$ExistingTraceDir = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
. (Join-Path $RepoRoot "scripts\ops\Resolve-ModelRoot.ps1")
$ModelRoot = Resolve-MaintidocModelRoot -RepoRoot $RepoRoot
Set-Location $RepoRoot

if (-not $RunId) {
    $RunId = "r1-baseline-" + (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
}
$OutDir = Join-Path $RepoRoot "data\phase7\s2\recovery\$RunId"
if (Test-Path $OutDir) {
    throw "Immutable run directory already exists: $OutDir"
}
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$TraceDir = if ($ExistingTraceDir) { $ExistingTraceDir } else { Join-Path $OutDir "traces" }
New-Item -ItemType Directory -Path $TraceDir -Force | Out-Null

# Snapshot system state
$os = Get-CimInstance Win32_OperatingSystem
$gpu = ""
try { $gpu = (nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu --format=csv,noheader) -join "; " } catch { $gpu = "unavailable" }
$gitHead = (git rev-parse --short HEAD).Trim()
$gitBranch = (git branch --show-current).Trim()
$gitDirty = @((git status --porcelain)).Count

$preEnv = [ordered]@{
    run_id = $RunId
    captured_at_utc = (Get-Date).ToUniversalTime().ToString("o")
    branch = $gitBranch
    head = $gitHead
    dirty_entries = $gitDirty
    ram_free_gb = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
    ram_total_gb = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2)
    commit_free_gb = [math]::Round($os.FreeVirtualMemory / 1MB, 2)
    commit_total_gb = [math]::Round($os.TotalVirtualMemorySize / 1MB, 2)
    model_root = $ModelRoot
    model_root_reachable = [bool](Test-Path -LiteralPath $ModelRoot)
    gpu = $gpu
    origin = $Origin
    cases_file = $CasesFile
}
$preEnv | ConvertTo-Json -Depth 4 | Set-Content -Path (Join-Path $OutDir "pre-run-environment.json") -Encoding UTF8

$Py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    throw "Virtualenv python not found at $Py"
}

$ServerProc = $null
$BrowserReport = Join-Path $OutDir "browser-capture.json"
$EvalOutput = Join-Path $OutDir "evaluation.json"
$ServerLog = Join-Path $OutDir "server.stdout.log"
$ServerErr = Join-Path $OutDir "server.stderr.log"

try {
    if (-not $ServerAlreadyRunning) {
        if (-not $RuntimeEnvFile) {
            throw "Provide -RuntimeEnvFile <path-to-private-runtime.json> or use -ServerAlreadyRunning."
        }
        if (-not $RunDir) {
            $RunDir = (Split-Path (Split-Path $RuntimeEnvFile -Parent) -Parent)
        }
        $env:MAINTIDOC_OBSERVABILITY_MODE = "local"
        $env:MAINTIDOC_OBSERVABILITY_DIR = $TraceDir
        $env:PYTHONPATH = "src;scripts\phase1"
        $ServerProc = Start-Process -FilePath $Py `
            -ArgumentList @("scripts\phase5\serve_s2.py", "--runtime", $RuntimeEnvFile) `
            -WorkingDirectory $RepoRoot `
            -RedirectStandardOutput $ServerLog `
            -RedirectStandardError $ServerErr `
            -PassThru -NoNewWindow

        $startWait = Get-Date
        $ready = $false
        while (((Get-Date) - $startWait).TotalSeconds -lt 90) {
            if ($ServerProc.HasExited) {
                throw "serve_s2.py exited early with code $($ServerProc.ExitCode). Check $ServerErr"
            }
            try {
                $r = Invoke-WebRequest -Uri "$Origin/" -UseBasicParsing -TimeoutSec 2
                if ($r.StatusCode -eq 200) { $ready = $true; break }
            } catch {
                Start-Sleep -Milliseconds 500
            }
        }
        if (-not $ready) {
            throw "Server did not become reachable at $Origin within 90s."
        }
        Write-Host ("Server reachable in {0:N2}s (PID {1})" -f ((Get-Date) - $startWait).TotalSeconds, $ServerProc.Id)
    }

    if (-not $RunDir) {
        throw "Provide -RunDir <path-with-private-credentials.json>."
    }

    if (-not $env:PLAYWRIGHT_CHROMIUM_EXECUTABLE) {
        $autoExe = Get-ChildItem "$env:LOCALAPPDATA\ms-playwright\chromium_headless_shell-*\chrome-headless-shell-win64\chrome-headless-shell.exe" -ErrorAction SilentlyContinue |
            Sort-Object FullName -Descending | Select-Object -First 1
        if ($autoExe) {
            $env:PLAYWRIGHT_CHROMIUM_EXECUTABLE = $autoExe.FullName
        }
    }
    $env:MAINTIDOC_R1_LIVE = "1"
    $env:MAINTIDOC_SMOKE_ORIGIN = $Origin
    $env:MAINTIDOC_SMOKE_RUN_DIR = (Resolve-Path $RunDir).Path
    $env:MAINTIDOC_SMOKE_USER = $User
    $env:MAINTIDOC_R1_CASES = (Resolve-Path $CasesFile).Path
    $env:MAINTIDOC_SMOKE_REPORT = $BrowserReport

    Push-Location (Join-Path $RepoRoot "frontend")
    try {
        npx playwright test e2e/r1-recovery-live.spec.ts --reporter=list | Tee-Object -FilePath (Join-Path $OutDir "playwright.log")
    } finally {
        Pop-Location
    }

    # Combine all trace files written in TraceDir into one jsonl for evaluation
    $combinedTraces = Join-Path $OutDir "combined-traces.jsonl"
    Get-ChildItem -Path $TraceDir -Filter "traces-*.jsonl" -ErrorAction SilentlyContinue |
        Sort-Object Name |
        ForEach-Object { Get-Content $_.FullName -Encoding UTF8 } |
        Set-Content -Path $combinedTraces -Encoding UTF8

    $evalArgs = @(
        "scripts\phase7\recovery\eval_protocol.py",
        "--report", $BrowserReport,
        "--cases", (Resolve-Path $CasesFile).Path,
        "--output", $EvalOutput
    )
    if ((Test-Path $combinedTraces) -and ((Get-Item $combinedTraces).Length -gt 0)) {
        $evalArgs += @("--traces", $combinedTraces)
    }
    $env:PYTHONPATH = "src"
    & $Py @evalArgs
}
finally {
    if ($ServerProc -and -not $ServerProc.HasExited) {
        Stop-Process -Id $ServerProc.Id -Force -ErrorAction SilentlyContinue
        Write-Host "Stopped spawned server PID $($ServerProc.Id)"
    }
}

Write-Host "R1 baseline artifacts written to: $OutDir"
