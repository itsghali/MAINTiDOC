@echo off
setlocal
echo [P6-S2] Starting the local retrieval comparison...
pushd "%~dp0..\.." || exit /b 1
set "PYTHONPATH=%CD%\src"
set "PYTHONUTF8=1"
".venv\Scripts\python.exe" -B -u "scripts\phase6\run_s2_retrieval_pilot.py" %*
set "P6_EXIT=%ERRORLEVEL%"
popd
pause
exit /b %P6_EXIT%
