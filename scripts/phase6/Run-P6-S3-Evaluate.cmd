@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"

".venv\Scripts\python.exe" -B -u "scripts\phase6\launch_s3.py" evaluate %*
set "P6_EXIT=%ERRORLEVEL%"
popd
exit /b %P6_EXIT%
