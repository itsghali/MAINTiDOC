param(
    [switch]$Benchmark,
    [switch]$GenericPreview,
    [switch]$TestOnly,
    [ValidateRange(1024,65535)][int]$Port = 8501,
    [switch]$ApplicationRouting,
    [switch]$Expanded,
    [switch]$Qualification,
    [ValidateSet(1,2,3)][int]$Repetitions = 1,
    [ValidateSet("reference","zero-shortlist","depth-3","depth-5","adaptive","scoped-zero","scoped-compact","scoped-parallel","scoped-linked","generic")][string[]]$Mode
)
$ErrorActionPreference = "Stop"
if ($TestOnly -and ($Benchmark -or $GenericPreview)) { throw "TestOnly is a separate validation mode." }
if ($GenericPreview -and $Benchmark) { throw "GenericPreview is an interactive-only option." }
if ($ApplicationRouting -and -not $Benchmark) { throw "ApplicationRouting requires -Benchmark." }
$root = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
Push-Location -LiteralPath $root
$variables = @{
    PYTHONPATH = "$root\src;$root\scripts\phase1;$root\scripts\phase6"
    PYTHONUTF8 = "1"
    MAINTIDOC_NETWORK_PROFILE = "local-v1"
    MAINTIDOC_OBSERVABILITY_MODE = "off"
    MAINTIDOC_ASSISTANT_RUNTIME = "optimized"
    MAINTIDOC_CANDIDATE_RETRIEVAL = "1"
    MAINTIDOC_REQUEST_SERVICE_REUSE = "1"
    MAINTIDOC_QWEN_FIRST = "1"
    MAINTIDOC_PREWARM = "1"
    MAINTIDOC_REACTIVE_UI = "1"
    MAINTIDOC_TEXT_FIRST = $(if ($GenericPreview) { "1" } else { "0" })
    MAINTIDOC_GENERIC_PREVIEW = $(if ($GenericPreview) { "1" } else { "0" })
    LANGSMITH_TRACING = "false"
    LANGCHAIN_TRACING_V2 = "false"
}
$previous = @{}
try {
    foreach ($name in $variables.Keys) {
        $previous[$name] = [Environment]::GetEnvironmentVariable($name, "Process")
        [Environment]::SetEnvironmentVariable($name, $variables[$name], "Process")
    }
    $python = Join-Path $root ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        throw "Existing MAINTiDOC Python environment is required."
    }
    if ($Benchmark -or $TestOnly) {
        # Keep mock-worker tests independent of real runtime configuration.
        $testFlags = @("MAINTIDOC_CANDIDATE_RETRIEVAL", "MAINTIDOC_REQUEST_SERVICE_REUSE",
                       "MAINTIDOC_QWEN_FIRST", "MAINTIDOC_PREWARM", "MAINTIDOC_REACTIVE_UI",
                       "MAINTIDOC_GENERIC_PREVIEW", "MAINTIDOC_TEXT_FIRST")
        $env:MAINTIDOC_ASSISTANT_RUNTIME = "original"
        foreach ($flag in $testFlags) {
            [Environment]::SetEnvironmentVariable($flag, $null, "Process")
        }
        & $python -B -m pytest -q tests/test_reactive_rag.py tests/test_runtime_integration.py tests/test_corpus.py tests/test_live_workflow.py tests/test_prompt_composition.py tests/test_request_router.py tests/test_request_service_bindings.py tests/test_generic_ranking.py
        if ($LASTEXITCODE -ne 0) { throw "Focused unit gate failed; no live run started." }
        if ($TestOnly) { return }
        $env:MAINTIDOC_ASSISTANT_RUNTIME = "optimized"
        foreach ($flag in $testFlags) {
            [Environment]::SetEnvironmentVariable($flag, $variables[$flag], "Process")
        }
        $arguments = @("-B", "-u", "scripts/phase6/run_reactive_rag.py", "--repetitions", "$Repetitions")
        if ($Expanded) { $arguments += "--expanded" }
        if ($Qualification) { $arguments += "--qualification" }
        if ($ApplicationRouting) { $arguments += "--application-routing" }
        foreach ($item in $Mode) { $arguments += @("--mode", $item) }
        & $python @arguments
    } else {
        if ($Expanded -or $Qualification -or $Mode) { throw "Benchmark options require -Benchmark." }
        & $python -B -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port $Port
    }
    if ($LASTEXITCODE -ne 0) { throw "Reactive run did not pass or was interrupted (exit $LASTEXITCODE). See the preserved output." }
} finally {
    foreach ($name in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($name, $previous[$name], "Process")
    }
    Pop-Location
}
