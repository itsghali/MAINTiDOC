# Local-Reference Regression Run

The GitHub Actions workflow `.github/workflows/reference-regression.yml` runs the `hosted-portable` job, where tests marked `requires_local_assets` auto-skip with an explicit reason because local manuals, catalogues, exports, `D:\models`, Docker, and CUDA are not present on hosted runners.

The owner executes the full `local-reference` run on the workstation where all local assets are present. The local bar is unchanged: **zero failures** across the full local suite and **692 passed, 0 skipped, 0 failed** on the reference suite.

## Commands (PowerShell)

```powershell
$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$outDir = "data/consolidation/$stamp"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$env:PYTHONPATH = 'src'
$suite = Get-Content scripts/phase6/reference-regression-tests.txt
.\.venv\Scripts\python.exe -B -X utf8 -m pytest @suite -q -p no:cacheprovider --junitxml "$outDir/reference-regression.xml"
(Get-FileHash "$outDir/reference-regression.xml" -Algorithm SHA256).Hash.ToLowerInvariant()
```

Full offline local regression (excluding the 7 live Docker/Honeywell suites):

```powershell
$live = @('test_s1_ingestion.py', 'test_s2_honeywell.py', 'test_s3_honeywell.py',
          'test_s4_contracts.py', 'test_s4_honeywell.py', 'test_s4_ocr_control.py', 'test_s4_qdrant_readiness.py')
$tests = @(Get-ChildItem tests/test_*.py | Where-Object { $_.Name -notin $live } | ForEach-Object { $_.FullName })
.\.venv\Scripts\python.exe -B -X utf8 -m pytest @tests -q -p no:cacheprovider --junitxml "$outDir/local-regression.xml"
(Get-FileHash "$outDir/local-regression.xml" -Algorithm SHA256).Hash.ToLowerInvariant()
```
