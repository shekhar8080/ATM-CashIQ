$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& .\.venv\Scripts\python.exe -m src.pipeline.run_pipeline --skip-etl --budget 30000000 --allow-emergency
exit $LASTEXITCODE
