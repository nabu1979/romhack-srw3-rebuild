#!/bin/sh
# Private authored source tests; no new license grant.
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 verify_sources.py
python3 test_source.py
python3 -O verify_sources.py
python3 -O test_source.py
