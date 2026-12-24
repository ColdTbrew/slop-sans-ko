#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON_BIN="${PYTHON_BIN:-python3}"
"$PYTHON_BIN" src/train_scorer.py
"$PYTHON_BIN" src/build.py
"$PYTHON_BIN" tests/test_font.py
"$PYTHON_BIN" tests/verify_browser.py
