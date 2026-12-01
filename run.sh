#!/bin/bash
# Starts the app. Args get passed through (e.g. --demo fan_blade_anomaly)
set -euo pipefail
cd "$(dirname "$0")"
exec python3 backend/main.py "$@"
