@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
set "PYTHONPATH=%CD%\src"
set "PYTHONUTF8=1"
".venv\Scripts\python.exe" -B -u "scripts\phase6\check_s3_inputs.py" %*
set "P6_EXIT=%ERRORLEVEL%"
popd
exit /b %P6_EXIT%
