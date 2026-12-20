[CmdletBinding()]
param(
    [ValidateRange(1, 6)]
    [int]$AgentCount = 6,
    [switch]$Preview
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..')).Path
$brief = Join-Path $PSScriptRoot 'RECOVERY_TEAM.md'
$codex = Get-Command codex -CommandType Application -ErrorAction Stop | Select-Object -First 1
$branch = (& git -C $repo --no-optional-locks branch --show-current | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $branch -ne 'feat/p7-s2-latency-quality') {
    throw "Expected the existing feat/p7-s2-latency-quality branch; found '$branch'. No branch changed."
}
if (-not (Test-Path -LiteralPath $brief -PathType Leaf)) { throw "Missing team brief: $brief" }

$prompt = @"
Activate ENGINE Deliver First. You are the MAINTiDOC recovery lead, not a solo implementer.
Read AGENTS.md and scripts/phase7/recovery/RECOVERY_TEAM.md, RECOVERY_STATUS.md and R2_PLAN.md.
Follow the recovery team brief and the latest recorded owner decisions. Preserve the dirty worktree.
Use actual native Codex subagents, up to $AgentCount concurrent subagents, to execute the six assigned workstreams in dependency order. Begin with evidence and file ownership coordination. If an existing recovery session is writing to this checkout, stop and coordinate rather than compete with it. Only the lead may integrate shared files and run real model-backed qualification. Batch implementation and tests through the authorized R2-R8 scope; retain the final human gate and all security invariants. Do not commit, push, merge, close the sprint or open P7-S3. Report measured results and remaining blockers honestly.
"@

# Codex -c parses TOML values and falls back to raw strings. Bare strings
# avoid nested quote loss in Windows PowerShell's native argument handling.
$codexArgs = @(
    '--cd', $repo,
    '-c', 'agents.enabled=true',
    '-c', "agents.max_concurrent_threads_per_session=$AgentCount",
    '-c', 'agents.default_subagent_reasoning_effort=medium',
    '-c', 'model_reasoning_effort=high',
    $prompt
)

Write-Host "MAINTiDOC Codex recovery team" -ForegroundColor Cyan
Write-Host "Repository: $repo"
Write-Host "Branch: $branch"
Write-Host "Codex: $($codex.Source)"
Write-Host "Lead: high reasoning; subagents: medium reasoning; concurrency: $AgentCount"
Write-Host "Model: inherited from your Codex configuration"
Write-Host "Global configuration and security permissions: unchanged"
Write-Host "Real-model runs: serialized by the lead"

if ($Preview) {
    Write-Host "`nPreview only: no Codex session or model started." -ForegroundColor Green
    Write-Host "`nCLI arguments:"
    $codexArgs | ForEach-Object { Write-Host $_ }
    return
}

Push-Location -LiteralPath $repo
try {
    & $codex.Source @codexArgs
    if ($LASTEXITCODE -ne 0) { throw "Codex exited with code $LASTEXITCODE" }
}
finally { Pop-Location }
