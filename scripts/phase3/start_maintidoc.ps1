param(
    [switch]$Check,
    [string]$Runtime
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$serveScript = Join-Path $projectRoot 'scripts\phase5\serve_s2.py'
$defaultRuntime = Join-Path $projectRoot 'data\phase7\s1-smoke\idp\private\runtime.json'
$infraPath = Join-Path $projectRoot 'data\phase7\s1-smoke\idp\infrastructure.json'
$frontendDist = Join-Path $projectRoot 'frontend\dist\index.html'
$dotEnvPath = Join-Path $projectRoot '.env'
$allowedDotEnvKeys = @(
    'LANGSMITH_API_KEY',
    'LANGSMITH_ENDPOINT',
    'LANGSMITH_PROJECT',
    'LANGSMITH_WORKSPACE_ID',
    'MAINTIDOC_OBSERVABILITY_MODE'
)

function Import-LangSmithDotEnv {
    param([string]$Path, [string[]]$AllowedKeys)
    if (-not (Test-Path -LiteralPath $Path)) { return $false }
    $loaded = $false
    foreach ($rawLine in (Get-Content -LiteralPath $Path -Encoding UTF8)) {
        $line = $rawLine.Trim()
        if ([string]::IsNullOrWhiteSpace($line) -or $line.StartsWith('#')) { continue }
        if ($line.StartsWith('export ')) { $line = $line.Substring(7).Trim() }
        $eq = $line.IndexOf('=')
        if ($eq -lt 1) { continue }
        $key = $line.Substring(0, $eq).Trim()
        if ($AllowedKeys -notcontains $key) { continue }
        $val = $line.Substring($eq + 1).Trim()
        if ($val.Length -ge 2 -and (($val.StartsWith('"') -and $val.EndsWith('"')) -or ($val.StartsWith("'") -and $val.EndsWith("'")))) {
            $val = $val.Substring(1, $val.Length - 2)
        }
        if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($key, 'Process'))) {
            [Environment]::SetEnvironmentVariable($key, $val, 'Process')
            $loaded = $true
        }
    }
    return $loaded
}

if ([string]::IsNullOrWhiteSpace($Runtime)) {
    $Runtime = $defaultRuntime
}

function Test-LocalPortOpen {
    param([string]$HostName, [int]$Port)
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $async = $client.BeginConnect($HostName, $Port, $null, $null)
        if (-not $async.AsyncWaitHandle.WaitOne(500, $false)) { return $false }
        $client.EndConnect($async)
        return $true
    }
    catch { return $false }
    finally { $client.Dispose() }
}

function Test-HttpReady {
    param([string]$Url)
    try {
        $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        return ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 500)
    }
    catch { return $false }
}

function Get-GpuMemoryState {
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if (-not $smi) { return $null }
    try {
        $line = (& $smi.Source --query-gpu=memory.used,memory.total,pstate,clocks.sm,clocks.max.sm --format=csv,noheader,nounits 2>$null | Select-Object -First 1)
        if ([string]::IsNullOrWhiteSpace($line)) { return $null }
        $parts = $line.Split(',') | ForEach-Object { $_.Trim() }
        return [pscustomobject]@{ UsedMiB = [int]$parts[0]; TotalMiB = [int]$parts[1]; PState = $parts[2]; SmClock = $parts[3]; SmClockMax = $parts[4] }
    }
    catch { return $null }
}

function Invoke-GpuExclusivity {
    # R10 (owner decision 2026-12-21): the 8 GB GPU must hold Qwen (about 4.7 GB) plus the
    # fp16 reranker (about 1.1 GB). A second Ollama runner silently halves VRAM and
    # dropped Qwen from about 53 to about 8 tokens/s in the R6 Web run.
    # Set MAINTIDOC_GPU_EXCLUSIVE=0 to only warn.
    $enforce = $env:MAINTIDOC_GPU_EXCLUSIVE -ne '0'
    # Keep the project's own Ollama (127.0.0.1:11435, C:\models store) and its runner:
    # reusing it skips the ~15 s server start and ~12 s Qwen load on restart.
    $keep = @()
    $listener = Get-NetTCPConnection -LocalAddress '127.0.0.1' -LocalPort 11435 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        $keep += [int]$listener.OwningProcess
        $keep += @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$($listener.OwningProcess)" -ErrorAction SilentlyContinue |
            ForEach-Object { [int]$_.ProcessId })
    }
    $stray = @(Get-Process -Name 'ollama app', 'ollama', 'llama-server' -ErrorAction SilentlyContinue |
        Where-Object { $keep -notcontains $_.Id })
    foreach ($proc in $stray) {
        if ($enforce) {
            Write-Host "GPU exclusivity: stopping stray $($proc.ProcessName) (PID $($proc.Id)) not owned by MAINTiDOC."
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        }
        else {
            Write-Host "WARNING: stray $($proc.ProcessName) (PID $($proc.Id)) shares the GPU; answers will be slower."
        }
    }
    if ($stray.Count -gt 0 -and $enforce) { Start-Sleep -Seconds 3 }

    $battery = Get-CimInstance -ClassName Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($battery -and $battery.BatteryStatus -ne 2) {
        Write-Host 'WARNING: laptop is on battery; the GPU is throttled. Plug in AC power for normal answer latency.'
    }

    $gpu = Get-GpuMemoryState
    if ($null -eq $gpu) {
        Write-Host 'WARNING: nvidia-smi unavailable; GPU exclusivity not verified.'
        return
    }
    Write-Host "GPU before start: $($gpu.UsedMiB)/$($gpu.TotalMiB) MiB used, pstate $($gpu.PState), SM clock $($gpu.SmClock)/$($gpu.SmClockMax) MHz."
    $limit = 2048
    if (-not [string]::IsNullOrWhiteSpace($env:MAINTIDOC_GPU_FOREIGN_LIMIT_MIB)) {
        $limit = [int]$env:MAINTIDOC_GPU_FOREIGN_LIMIT_MIB
    }
    if ($listener) {
        # The kept project runner may already hold Qwen (about 4.7 GB) in VRAM.
        $limit += 5120
    }
    if ($gpu.UsedMiB -gt $limit) {
        $message = "Other programs already use $($gpu.UsedMiB) MiB of GPU memory (limit $limit MiB). Close GPU-heavy applications and retry."
        if ($enforce) { throw $message }
        Write-Host "WARNING: $message"
    }
}

try {
    if (-not (Test-Path -LiteralPath $pythonPath)) {
        throw 'MAINTiDOC Python environment is missing.'
    }
    if (-not (Test-Path -LiteralPath $serveScript)) {
        throw 'MAINTiDOC web server launcher (scripts/phase5/serve_s2.py) is missing.'
    }
    Set-Location -LiteralPath $projectRoot
    $env:PYTHONPATH = "$(Join-Path $projectRoot 'src');$(Join-Path $projectRoot 'scripts\phase1')"
    if ([string]::IsNullOrWhiteSpace($env:MAINTIDOC_MODEL_ROOT)) {
        $env:MAINTIDOC_MODEL_ROOT = 'C:/models'
    }
    if ([string]::IsNullOrWhiteSpace($env:MAINTIDOC_DOCUMENTARY_PROFILE)) {
        # R10: the generic route carries the R6/R7 evidence-selection and grounding
        # fixes (R7: 11/18 correct, 0 hallucination; R9: 17/21). Revert with
        # $env:MAINTIDOC_DOCUMENTARY_PROFILE = 'interactive'.
        $env:MAINTIDOC_DOCUMENTARY_PROFILE = 'generic-comparison'
    }
    if ([string]::IsNullOrWhiteSpace($env:MAINTIDOC_ASSISTANT_RUNTIME)) {
        $localRuntimeSite = Join-Path $env:MAINTIDOC_MODEL_ROOT 'runtimes\maintidoc-ml-py312\site-packages'
        if (Test-Path -LiteralPath $localRuntimeSite) {
            $env:MAINTIDOC_ASSISTANT_RUNTIME = 'local'
        }
    }

    $dotEnvLoaded = Import-LangSmithDotEnv -Path $dotEnvPath -AllowedKeys $allowedDotEnvKeys
    $hasLangSmithKey = -not [string]::IsNullOrWhiteSpace($env:LANGSMITH_API_KEY)
    if ($hasLangSmithKey) {
        if (-not $env:LANGSMITH_API_KEY.StartsWith('lsv2_')) {
            throw 'Expected LANGSMITH_API_KEY beginning with lsv2_.'
        }
        if ([string]::IsNullOrWhiteSpace($env:LANGSMITH_ENDPOINT)) {
            $env:LANGSMITH_ENDPOINT = 'https://eu.api.smith.langchain.com'
        }
        if ($env:LANGSMITH_ENDPOINT.TrimEnd('/') -ne 'https://eu.api.smith.langchain.com') {
            throw 'Only the EU LangSmith endpoint (https://eu.api.smith.langchain.com) is allowed.'
        }
        if ([string]::IsNullOrWhiteSpace($env:LANGSMITH_PROJECT)) {
            $env:LANGSMITH_PROJECT = 'maintidoc-dev'
        }
        if ([string]::IsNullOrWhiteSpace($env:MAINTIDOC_OBSERVABILITY_MODE)) {
            $env:MAINTIDOC_OBSERVABILITY_MODE = 'langsmith'
        }
    }
    elseif ($env:MAINTIDOC_OBSERVABILITY_MODE -ne 'local') {
        $env:MAINTIDOC_OBSERVABILITY_MODE = 'off'
    }
    $env:LANGSMITH_TRACING = 'false'
    $env:LANGCHAIN_TRACING_V2 = 'false'

    if ($Check) {
        & $pythonPath -c 'import uvicorn; import maintidoc.security.web; import maintidoc.observability'
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        if (-not (Test-Path -LiteralPath $Runtime)) {
            Write-Host "WARNING: Runtime config not found: $Runtime"
            exit 1
        }
        if (-not (Test-Path -LiteralPath $frontendDist)) {
            Write-Host "WARNING: Built web UI not found: $frontendDist (run: npm --prefix frontend run build)"
            exit 1
        }
        $obsSummary = if ($hasLangSmithKey -and $env:MAINTIDOC_OBSERVABILITY_MODE -eq 'langsmith') {
            "langsmith-eu (project=$($env:LANGSMITH_PROJECT))"
        } else {
            $env:MAINTIDOC_OBSERVABILITY_MODE
        }
        Write-Host "Launcher dependencies, runtime config, and frontend dist: OK (observability=$obsSummary, dotenv=$dotEnvLoaded)"
        exit 0
    }

    if (-not (Test-Path -LiteralPath $Runtime)) {
        throw "Runtime config not found: $Runtime"
    }
    if (-not (Test-Path -LiteralPath $frontendDist)) {
        throw "Built web UI not found: $frontendDist. Run: npm --prefix frontend run build"
    }

    $cfg = Get-Content -LiteralPath $Runtime -Raw -Encoding UTF8 | ConvertFrom-Json
    $originUri = [Uri]$cfg.MAINTIDOC_WEB_ORIGIN
    $issuerUri = [Uri]$cfg.MAINTIDOC_AUTH_ISSUER
    $webUrl = $originUri.AbsoluteUri.TrimEnd('/')
    $webPort = $originUri.Port

    if (Test-LocalPortOpen -HostName '127.0.0.1' -Port $webPort) {
        Write-Host "MAINTiDOC web app is already listening on $webUrl"
        Start-Process $webUrl | Out-Null
        exit 0
    }

    # Ensure the local Keycloak IdP is reachable before starting the web server.
    $idpCheckUrl = "$($issuerUri.AbsoluteUri.TrimEnd('/'))/.well-known/openid-configuration"
    if (-not (Test-HttpReady -Url $idpCheckUrl)) {
        if (Test-Path -LiteralPath $infraPath) {
            $infra = Get-Content -LiteralPath $infraPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($infra.container -and (Get-Command docker -ErrorAction SilentlyContinue)) {
                Write-Host "Starting Keycloak container $($infra.container)..."
                & docker start $infra.container | Out-Null
            }
        }
        $deadline = (Get-Date).AddSeconds(60)
        while ((Get-Date) -lt $deadline -and -not (Test-HttpReady -Url $idpCheckUrl)) {
            Start-Sleep -Seconds 2
        }
        if (-not (Test-HttpReady -Url $idpCheckUrl)) {
            Write-Host "Keycloak IdP is not reachable at $idpCheckUrl"
            Write-Host 'Ensure Docker Desktop is running and the Keycloak container is started.'
            exit 1
        }
    }

    Invoke-GpuExclusivity

    Write-Host "Starting MAINTiDOC web app on $webUrl - keep this window open."
    Write-Host "Runtime: $Runtime"

    # Open the browser once the server starts listening on the configured port.
    Start-Job -ScriptBlock {
        param($Port, $Url)
        $deadline = (Get-Date).AddSeconds(90)
        while ((Get-Date) -lt $deadline) {
            $client = [System.Net.Sockets.TcpClient]::new()
            try {
                $async = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
                if ($async.AsyncWaitHandle.WaitOne(500, $false)) {
                    $client.EndConnect($async)
                    Start-Process $Url | Out-Null
                    return
                }
            }
            catch { }
            finally { $client.Dispose() }
            Start-Sleep -Milliseconds 500
        }
    } -ArgumentList $webPort, $webUrl | Out-Null

    & $pythonPath -X utf8 $serveScript --runtime $Runtime
    exit $LASTEXITCODE
}
catch {
    Write-Host 'MAINTiDOC could not start.'
    Write-Host $_.Exception.Message
    exit 1
}
