#!/usr/bin/env bash
set -euo pipefail

# Run script for Home Assistant OS add-on
# This script can be used to start the add-on manually or in CI

cd "$(dirname "$0")"

# Optional: run with uvicorn directly
exec uvicorn app.main:app --host 0.0.0.0 --port 8099
