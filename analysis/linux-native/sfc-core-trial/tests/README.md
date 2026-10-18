# Synthetic fixed-state core gate tests

`../test_trial_gate.cpp` constructs zero-initialized, synthetic 2 MiB RAM images,
32-register arrays, and `fixed_exchange::Result` values for each gate direction:
slot 62 attacking slot 7 (enemy), and slot 7 attacking slot 62 (GM).

It calls only `srw_trial::compute` and the pure SFC core evaluator. It does not
load a ROM, launch a game/runtime, install an observer, alter generated game code,
or use recorded live core results as expected values. These tests validate the
pure gate, not the runtime bridge, source identity verification, or a live battle.

## Coverage

There are **456 independent calls**: 58 applied, 8 prediction, and 390 rejected.
Every call snapshots and checks all RAM bytes, all 32 registers, and the full
source object. Applied calls must produce the expected result; prediction and
rejected calls must leave the output sentinel unchanged. Checks remain active
with `-DNDEBUG`.

The two normal fixtures use unrelated, hand-picked SFC operands. With the gate's
checked 100/100 frame morale, their expected damage values are 165 and 170. Each
is checked both against that explicit arithmetic expectation and against
`evaluate_prepared_core`. The source's precomputed core results are deliberately
different; only the prepared operands should determine the returned value.

Covered conditions include:

- Null pointers, wrong RAM sizes, invalid/misaligned/out-of-range stack pointers.
- All direction-register conditions and early prediction returns, even when
  later profile/source inputs are invalid.
- Each guarded base pointer below and above range, plus inclusive lower/upper
  valid endpoints for all six RAM bases.
- The runtime-derived stack value `0x801ff1c0`, the preceding aligned near-limit
  value `0x801ffa28`, the last aligned safe value `0x801ffa2c`, and rejection at
  `0x801ffa30`. The highest stack read is the byte at `SP + 0x5d0`.
- Both actors' slot, weapon slot, packed unit word, marker, active flag, robot
  and pilot identity/row, level/morale, HP/EN, status bytes, weapon stage, and tile.
- Each guarded bit in robot flag words, including both `w2` masks and all 16
  bits of `w4`; ignored stage/map nibbles are independently checked as accepted.
- Map/state conditions, all four descriptor pointers and every byte of their
  five-byte zero-status region, result pointer/flags, register constants, weapon
  frame address/ID/power/selector, frame morale/stats/terrain, and all four HP
  fields. Unsafe result/weapon pointers verify rejection before dereference.
- Both blocked flag combinations and their allowed one-sided cases, including
  weapon types immediately below and at the threshold.
- Each of the 12 non-overridden prepared-core fields outside its valid domain.
  Source morale fields are verified to be overwritten by the checked frame;
  unused direction inputs and cached source core outputs are ignored.
- Damage values 0, 9, 10, defender HP minus 1, defender HP, and defender HP plus 1.
- Repeated pure calls and an arbitrary incoming `s1` value.

All reachable, nonredundant logical guard conditions are forced to reject.
There are two intentional limitations to independent failure coverage:

1. `u(unit + 2) == rows[a]` is implied by the immediately preceding exact
   four-byte unit-word comparison. Mutating the row is rejected by that first
   comparison, so the later condition cannot independently become false.
2. The generic RAM-read bounds guard cannot fail after the exact RAM-size and
   stack/base/identity guards pass. Tests exercise those protective guards and
   their address endpoints instead of manufacturing an inaccessible internal
   read. Compiler-generated exception-allocation failure paths are not forced.

A fresh GCC coverage run reports **47/47 executable gate lines reached**, all
332 instrumented branches reached, and 82.23% of branches taken at least once.
The latter includes exception edges and the redundant/unreachable conditions
above; it is not a claim of 100% decision coverage.

## Run with the existing compiler

Run from `public/sfc-core-trial`. Binaries go to a temporary directory. No package
installation or network access is needed.

```sh
set -eu
build=$(mktemp -d /tmp/srw-trial-gate.XXXXXX)
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input'
for mode in O0 O2 sanitize; do
    case "$mode" in
        O0) flags='-O0 -g' ;;
        O2) flags='-O2 -DNDEBUG' ;;
        sanitize) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' ;;
    esac
    g++ $common $flags trial_gate.cpp ../sfc-core/sfc_core.cpp test_trial_gate.cpp \
        -o "$build/test-$mode"
    echo "=== $mode ==="
    ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 \
        UBSAN_OPTIONS=halt_on_error=1 "$build/test-$mode"
done
```

## Recorded result

2026-10-18, GCC `g++ (Debian 14.2.0-19) 14.2.0`:

```text
=== O0 ===
PASS: 456 synthetic trial-gate cases; RAM/register/source immutability checked on every call
=== O2 ===
PASS: 456 synthetic trial-gate cases; RAM/register/source immutability checked on every call
=== sanitize ===
PASS: 456 synthetic trial-gate cases; RAM/register/source immutability checked on every call
```

The first compile found `0x37e+selector` being tokenized as an invalid numeric
literal. The gate owner corrected it to `0x37eU + selector`. The owner also
expanded the stack bound after deriving the actual call-frame value; all final
runs above use `0x801ffa2c` as the upper bound. The test worker did not edit the
gate or runtime bridge.

## ARM64 cross-check

The same 456 cases passed with Debian GCC14 aarch64, O2/NDEBUG, under Debian QEMU user-mode. This validates target instruction/ABI behavior, not physical handheld operation. The first compile command omitted required project include directories; after adding those paths the unchanged test/gate sources built and passed. See `aarch64.log`.
