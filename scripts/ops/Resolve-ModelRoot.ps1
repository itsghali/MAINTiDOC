<#
.SYNOPSIS
    Resolve the MAINTiDOC model root exactly as the Python workers do.
.DESCRIPTION
    Dot-source this file, then call Resolve-MaintidocModelRoot -RepoRoot <repo>.
    Order: MAINTIDOC_MODEL_ROOT, otherwise maintidoc.config (DEFAULT_MODEL_ROOT) read
    through the project virtualenv. No drive letter is hardcoded here.
#>
function Resolve-MaintidocModelRoot {
    param([Parameter(Mandatory = $true)][string]$RepoRoot)
    if (-not [string]::IsNullOrWhiteSpace($env:MAINTIDOC_MODEL_ROOT)) {
        return $env:MAINTIDOC_MODEL_ROOT.Trim()
    }
    $python = Join-Path $RepoRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        throw "Cannot resolve the model root: set MAINTIDOC_MODEL_ROOT or create $python"
    }
    $src = Join-Path $RepoRoot 'src'
    $code = 'import sys; sys.path.insert(0, sys.argv[1]); from maintidoc.config import get_runtime_settings as g; print(g().model_root)'
    $root = & $python -c $code $src
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($root)) {
        throw 'Cannot resolve the model root from maintidoc.config'
    }
    return ([string]$root).Trim()
}
