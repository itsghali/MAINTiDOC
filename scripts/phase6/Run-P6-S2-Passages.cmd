@echo off
setlocal
echo [P6-S2] Starting the comparison on annotated passages...
pushd "%~dp0..\.." || exit /b 1
set "PYTHONPATH=%CD%\src"
set "PYTHONUTF8=1"
".venv\Scripts\python.exe" -B -u "scripts\phase6\run_s2_passage_pilot.py" --cuda %*
set "P6_EXIT=%ERRORLEVEL%"
popd
pause
exit /b %P6_EXIT%
