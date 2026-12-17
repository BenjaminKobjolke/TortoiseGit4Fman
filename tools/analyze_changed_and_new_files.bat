@echo off
setlocal
if not exist "%~dp0analyze_code_config.bat" (
    echo ERROR: analyze_code_config.bat not found. Copy analyze_code_config.example.bat and configure it. 1>&2
    exit /b 1
)
call "%~dp0analyze_code_config.bat"
if not defined CLI_ANALYZER_PATH (echo ERROR: CLI_ANALYZER_PATH is not configured. 1>&2 & exit /b 1)
if not defined LANGUAGE (echo ERROR: LANGUAGE is not configured. 1>&2 & exit /b 1)
set "PYTHON=%CLI_ANALYZER_PATH%\venv\Scripts\python.exe"
if not exist "%PYTHON%" (echo ERROR: Analyzer Python not found: "%PYTHON%" 1>&2 & exit /b 1)
if not exist "%CLI_ANALYZER_PATH%\main.py" (echo ERROR: Analyzer entry point not found. 1>&2 & exit /b 1)
pushd "%~dp0.." || exit /b 1
"%PYTHON%" "%CLI_ANALYZER_PATH%\main.py" --language %LANGUAGE% --path "." --only-changed --fail-on-warnings --verbosity minimal --output "code_analysis_results" --rules "code_analysis_rules.json"
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
