@echo off
setlocal
set "ROOT=%~dp0.."
pushd "%ROOT%" || exit /b 1
where uv >nul 2>nul
if errorlevel 1 (echo ERROR: uv is required. 1>&2 & set "RESULT=1" & goto cleanup)
if not exist ".venv\Scripts\python.exe" (echo ERROR: Run uv sync --locked --dev --python 3.14 first. 1>&2 & set "RESULT=1" & goto cleanup)
set "UV_PYTHON_DOWNLOADS=never"
uv run --locked --offline --no-sync python -m pytest -v tests --ignore=tests/integration
set "RESULT=%ERRORLEVEL%"
:cleanup
popd
exit /b %RESULT%
