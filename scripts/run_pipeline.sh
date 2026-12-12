#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec .venv/bin/python -m src.pipeline.run_pipeline --skip-etl --budget 30000000 --allow-emergency
