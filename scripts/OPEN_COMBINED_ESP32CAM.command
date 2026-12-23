#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 -u run_esp32cam.py --mode combined "$@"
