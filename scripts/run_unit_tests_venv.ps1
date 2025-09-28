$venv_python = Join-Path $PSScriptRoot "..\ontogen_env\Scripts\python.exe"
if (-Not (Test-Path $venv_python)) {
    Write-Error "Virtualenv python not found: $venv_python"
    exit 2
}
& $venv_python -m pytest tests/test_parse_prefix.py -q
