#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 -u viewer.py --mode combined "$@"
