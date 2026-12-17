# TortoiseGit4Fman

An fman plugin that exposes Git status and ignore workflows through TortoiseGit for Windows.

## Development checks

Use Python 3.14 and [uv](https://docs.astral.sh/uv/). The development environment is isolated from fman's interpreter:

```powershell
uv sync --locked --dev --python 3.14
cmd /c tools\run_tests.bat
cmd /c tools\run_integration_tests.bat
cmd /c tools\analyze_changed_and_new_files.bat
```

The test runners use the committed lockfile offline and without syncing; prepare the environment first. Unit tests exclude `tests/integration`; integration tests use real Git in disposable temporary repositories. Each test has a 120-second default timeout. A test failure returns nonzero; an empty suite is also an error. Update dependencies intentionally, then regenerate and review `uv.lock`.

The analyzer requires the shared Windows cli-code-analyzer checkout. On first setup, copy `tools\analyze_code_config.example.bat` to the ignored `tools\analyze_code_config.bat` and set `CLI_ANALYZER_PATH` to that checkout. Its changed-files analysis writes reports to `code_analysis_results/`; warnings and errors return nonzero.

Mocked tests do not prove fman host loading. For a real-host smoke check, in fman reload plugins, confirm Ctrl+G command discovery, and run Status in a disposable Git repository. Confirm displayed paths and navigation.
