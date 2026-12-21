param(
    [string]$Output,
    [string]$CandidateEvidence,
    [ValidateSet('candidate', 'fresh-24', 'holdout', 'cross-document', 'multimodal',
                 'photo-control', 'residency', 'reranker-replay', 'regression')]
    [string[]]$Lane,
    [switch]$FullCpuPreload,
    [switch]$IncludeLegacyLive
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$py = Join-Path $root '.venv/Scripts/python.exe'
$phase = Join-Path $root 'data/phase6'
$tracking = Join-Path $phase '.mlflow-env/Scripts/python.exe'
$bench = Join-Path $phase 's4'
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ')
if (!$Lane) {
    $Lane = @('candidate', 'fresh-24', 'multimodal', 'holdout', 'cross-document',
              'photo-control', 'residency', 'reranker-replay', 'regression')
}
$preload = @()
if ($FullCpuPreload) { $preload = @('--startup-preload', '--full-cpu-preload') }
if (!$Output) { $Output = Join-Path $bench "delivery-$stamp" }
if (Test-Path -LiteralPath $Output) { throw "Use a new output directory." }
$out = (New-Item -ItemType Directory -Path $Output).FullName
$oldPath = $env:PYTHONPATH
$oldUtf8 = $env:PYTHONUTF8
$oldRuntime = $env:MAINTIDOC_ASSISTANT_RUNTIME
$env:PYTHONPATH = "$root/src;$root/scripts/phase1"
$env:PYTHONUTF8 = '1'
$results = [ordered]@{}

function Record-Step {
    param([string]$Name, [scriptblock]$Action)
    try {
        & $Action
        $results[$Name] = @{ status = 'RECORDED'; error = $null }
    } catch {
        Write-Warning "$Name failed: $($_.Exception.Message)"
        $results[$Name] = @{ status = 'FAILED'; error = $_.Exception.Message }
    }
    $results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath "$out/lane-status.json" -Encoding utf8
}

function Run-Python {
    param([string[]]$Arguments)
    & $py -B -u @Arguments
    if ($LASTEXITCODE) { throw "Qualification step failed (exit $LASTEXITCODE): $($Arguments[0])" }
}

function Register-Result {
    param([string]$Label, [string]$Metrics, [string[]]$Artifacts)
    $arguments = @('scripts/phase6/track_p6_qualification.py', '--store', "$out/mlruns",
                   '--label', $Label, '--metrics', $Metrics)
    foreach ($artifact in $Artifacts) { $arguments += @('--artifact', $artifact) }
    & $tracking -B @arguments | Set-Content -LiteralPath "$out/mlflow-$Label.json" -Encoding utf8
    if ($LASTEXITCODE) { throw "Local MLflow registration failed: $Label" }
}

function Measure-Qualification {
    param([string]$Label, [string]$Dataset, [string]$RunnerLabel = $Label,
          [string[]]$Mode = @(), [string]$Existing)
    $folder = Join-Path $bench $Dataset
    if (!(Test-Path -LiteralPath "$folder/corpus-index.json")) {
        throw "Prepared qualification index required at $folder."
    }
    $audit = Join-Path $out "index-audit-$Label.json"
    Run-Python @('scripts/phase6/audit_p6s4_qualification_indexes.py', '--directory', $folder, '--output', $audit)
    $run = $Existing
    if (!$run) {
        $run = Join-Path $out $Label
        Run-Python (@('scripts/phase6/run_p6s4_qualification.py', $RunnerLabel, '--directory', $folder,
                     '--output', $run, '--documentary-profile', 'generic-comparison') + $preload + $Mode)
    }
    $metrics = Join-Path $out "metrics-$Label.json"
    Run-Python @('scripts/phase6/score_p6s4_qualification.py', $run, '--manifest', "$folder/manifest-validated.json",
                 '--output', $metrics)
    $ranks = Join-Path $out "ranks-$Label.json"
    Run-Python @('scripts/phase6/inspect_p6s4_qualification.py', $run, '--directory', $folder,
                 '--audit', $audit, '--output', $ranks)
    Register-Result $Label $metrics @("$run/benchmark.json", "$run/revision.json", "$folder/manifest-validated.json",
                                      "$folder/corpus-index.json", $audit, $ranks)
}

Push-Location -LiteralPath $root
try {
    $qualificationLanes = @($Lane | Where-Object { $_ -notin @('reranker-replay', 'regression') })
    if ($qualificationLanes.Count) {
        if (!(Test-Path -LiteralPath $tracking)) { throw "Existing local MLflow environment required." }
        $composeArgs = @('compose', '-p', 'maintidoc-p6s4-qualification', '--env-file', '.env.s1',
                         '-f', 'scripts/phase6/qualification.compose.yaml', 'start', '--wait', '--wait-timeout', '60')
        & docker @composeArgs
        if ($LASTEXITCODE) { throw "The existing isolated qualification stores must be healthy." }
    }
    $standard = 'qualification-50-v1'
    foreach ($name in $qualificationLanes) {
        Record-Step $name {
            switch ($name) {
                'candidate' { Measure-Qualification $name $standard -Existing $CandidateEvidence }
                'fresh-24' { Measure-Qualification $name 'qualification-i10-s5-fresh' -RunnerLabel 'holdout' }
                'holdout' { Measure-Qualification $name 'qualification-holdout-v1' }
                'cross-document' { Measure-Qualification $name 'qualification-cross-document-v1' }
                'multimodal' { Measure-Qualification $name $standard -Mode @('--paired-visual') }
                'photo-control' {
                    Measure-Qualification $name $standard -Mode @('--photo-control', "$bench/$standard/upload-control-v1.json")
                }
                'residency' { Measure-Qualification $name $standard -Mode @('--repeat-alternating', '3') }
            }
        }
    }
    if ('reranker-replay' -in $Lane) {
        Record-Step reranker-response-replay {
            Run-Python @('scripts/phase6/run_p6s4_reranker_response_replay.py', '--output', "$out/reranker-replay", '--live')
        }
    }

    $env:MAINTIDOC_ASSISTANT_RUNTIME = 'original'
    $live = @('test_s1_ingestion.py', 'test_s2_honeywell.py', 'test_s3_honeywell.py',
              'test_s4_contracts.py', 'test_s4_honeywell.py', 'test_s4_ocr_control.py', 'test_s4_qdrant_readiness.py')
    $tests = @(Get-ChildItem tests/test_*.py | Where-Object { $_.Name -notin $live } |
               ForEach-Object { $_.FullName })
    if ('regression' -in $Lane) {
        Record-Step local-regression {
            Run-Python (@('-m', 'pytest', '-q', "--junitxml=$out/local-regression.xml") + $tests)
        }
    }
    if ($IncludeLegacyLive) {
        Record-Step legacy-live {
            Run-Python @('scripts/phase1/run_s4_validation.py', '--output', "$out/legacy-live",
                         '--run-id', "p6$($stamp -replace '\W','')")
        }
    }
    Write-Output "Recorded qualification evidence at $out. Score semantic reviews against the new answers."
    if ($results.Values.status -contains 'FAILED') { exit 1 }
} finally {
    $env:PYTHONPATH = $oldPath
    $env:PYTHONUTF8 = $oldUtf8
    $env:MAINTIDOC_ASSISTANT_RUNTIME = $oldRuntime
    Pop-Location
}
