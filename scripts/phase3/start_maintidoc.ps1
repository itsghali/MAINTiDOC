param([switch]$Check)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'

try {
    if (-not (Test-Path -LiteralPath $pythonPath)) {
        throw 'MAINTiDOC Python environment is missing.'
    }
    Set-Location -LiteralPath $projectRoot
    $env:PYTHONPATH = Join-Path $projectRoot 'src'
    if ($Check) {
        & $pythonPath -c 'import streamlit; import maintidoc.observability'
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        Write-Host 'Launcher dependencies: OK'
        exit 0
    }

    Write-Host 'MAINTiDOC - LangSmith EU tracing'
    Write-Host 'The key is used in memory only; it is not saved to disk.'
    if ([string]::IsNullOrWhiteSpace($env:LANGSMITH_API_KEY) -or
        $env:LANGSMITH_ENDPOINT -ne 'https://eu.api.smith.langchain.com') {
        $secureKey = Read-Host 'Paste EU API key HERE, then press Enter (input hidden)' -AsSecureString
        $env:LANGSMITH_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password.Trim()
        Remove-Variable secureKey
        # Workspace IDs from another regional account must not be inherited.
        Remove-Item Env:LANGSMITH_WORKSPACE_ID -ErrorAction SilentlyContinue
    }
    if (-not $env:LANGSMITH_API_KEY.StartsWith('lsv2_')) {
        throw 'Expected a LangSmith key beginning with lsv2_. Restart the launcher and paste only the EU key at the prompt.'
    }
    $env:LANGSMITH_ENDPOINT = 'https://eu.api.smith.langchain.com'
    if ([string]::IsNullOrWhiteSpace($env:LANGSMITH_PROJECT)) {
        $env:LANGSMITH_PROJECT = 'maintidoc-dev'
    }
    $env:MAINTIDOC_OBSERVABILITY_MODE = 'langsmith'
    $env:LANGSMITH_TRACING = 'false'
    $env:LANGCHAIN_TRACING_V2 = 'false'
    Write-Host 'Opening http://127.0.0.1:8501 - keep this window open.'
    & $pythonPath -m streamlit run (Join-Path $projectRoot 'streamlit_app.py') --server.address 127.0.0.1 --server.port 8501 --server.headless false
    exit $LASTEXITCODE
}
catch {
    # Do not print exception messages: dependencies may include request details.
    Write-Host 'MAINTiDOC could not start. Check the Python environment, EU key, and whether port 8501 is already in use.'
    exit 1
}
