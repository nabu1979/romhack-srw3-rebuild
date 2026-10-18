#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
for opt in 0 2; do
    gcc -std=c11 -Wall -Wextra -Werror -O"$opt" input_word.c test_input_word.c -o .build/input-o"$opt"
    .build/input-o"$opt"
done
gcc -std=c11 -Wall -Wextra -Werror -O1 -g -fsanitize=undefined -fno-sanitize-recover=all input_word.c test_input_word.c -o .build/input-ubsan
.build/input-ubsan
gcc -std=c11 -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all input_word.c test_input_word.c -o .build/input-asan
# The execution environment does not support LeakSanitizer's ptrace checks.
# This converter allocates nothing; leak checking is explicitly not claimed.
ASAN_OPTIONS=detect_leaks=0 .build/input-asan
python3 -B -m unittest -v test_design_contract.py
python3 -B -O -m unittest -v test_design_contract.py
python3 -B audit_static.py > .build/static-normal.json
python3 -B -O audit_static.py > .build/static-optimized.json
cmp .build/static-normal.json .build/static-optimized.json
cp .build/static-normal.json static-evidence.json
