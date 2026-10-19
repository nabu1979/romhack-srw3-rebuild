#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
output=${1:?Pass a new absent absolute directory under the project private root}
PYTHONDONTWRITEBYTECODE=1 python "$here/test_recovery.py" --output "$output"
PYTHONDONTWRITEBYTECODE=1 python "$here/test_support.py" --prepared "$output"
