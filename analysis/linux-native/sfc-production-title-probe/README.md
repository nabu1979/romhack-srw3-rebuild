# Bounded title-only candidate boot probe

Private authored prototype; no new license grant. Original dependency notices
remain in their original files. This target is a limited integration experiment:
`native_ready=false`, no ordinary-card host connection, no qualified battle, no
user-play/distribution claim. This directory contains no game/save/seed payload.

## Implemented boundary

The new bridge owns one production Host and no rifle/saber endpoint. Actual
process environment is snapshotted and parsed before source/root preparation.
The following explicit environment is mandatory:

- `SRW_SFC_TITLE_PROBE=title_exit_only_v1`
- `SRW_SFC_RUNTIME_MODE=ordinary_card_no_battle_v1`
- `SRW_SFC_BOOT_POLICY=reserve_warmup_plus_one_v1`
- `SRW_SFC_STATE_ROOT`: new, already-created, owner-only absolute directory
- `SRW_SFC_OWNED_ROM`: exact authenticated original SFC source absolute path
- `SRW_SFC_OWNED_BOOT`: exact authenticated original BOOT source absolute path
- `SRW_SFC_PROFILE_OUTCOME_AUDIT=1`

Remove all old `SRW_SFC_` options, `PSX_LOAD_SLOT`, and `PSX_SRW_VISUAL_` options.
Unknown/duplicate options in those protected namespaces reject even when empty.
Other ordinary runtime/display/control options are inherited from the verified
base runtime and belong to the parent's restricted title-only harness. No PST,
ring fixture, receipt or previous card is copied into this target. New empty
ordinary-card storage is separate from the candidate seed reservation root.
No gameplay, NEW GAME, CONTINUE, save/load, or restoration input is permitted by
the experiment's operation plan. Title navigation needed to display the title,
then the existing normal host quit, is the entire native acceptance scope.

All fallible source/root/card-core allocation and atexit registration finish
before reservation. Snapshot and rewind blocks are set before durable startup.
The exact main recipe places prepare/start once before `session_reboot`, after
the original initial block resets and resolved paths. A second hook immediately
inside that label permits one guest entry and rejects every later host reboot
before any reset. Every subsequent nonowning notification also verifies both
blocks remain set and stops if either is lost. Normal guest title VM transitions never call this hook.

The frozen candidate reserves a next-boot record before publishing one running
ring. First missing-record startup uses Linux getrandom; existing valid records
never request entropy. No missing SFC SRAM is inferred. Errors terminate with a
fixed classification and exit 86. No fallback, retry, rollback, repair or reseed
is attempted. Post-rename uncertainty is terminal; the existing Runtime's poison
contract is retained. The root lock lives with the Host through process exit.

Every enumerated owning historical rifle ABI entry immediately stops, without
reading CPU, guest RAM, return values or RNG values. Restore/reset and obsolete
test-bootstrap exports also stop. Six existing unconditional nonowning VM/
cleanup notices only check the booted idle host and return zero. They cannot
admit an encounter or mutate the ring. All 31 prior host TUs are removed.

This closes the fixed hooks, not every unproven normal-play battle dispatch.
Full combat coverage is not claimed or required for the bounded title probe.
Ordinary-card native callbacks are removed from shard122 by reversing exactly
four additions and two declarations. The production card core is allocated by
Host but unreachable from native guest callbacks in this target.

## Host outcomes and acceptance

Only lifecycle counts and fixed failure classes are added to stderr:

- `SRW_SFC_TITLE_PROBE outcome=boot`: boot=1, first/second generation=1/2,
  entropy_requests=1/0, guest_entries=0, publication=0, completed=0.
- `outcome=guest-entry`: same values, guest_entries=1.
- `outcome=process-exit`: same values after an internal full-ring/idle/counter
  check. This means an ordinary process-exit handler ran. It does not by itself
  prove title visibility or distinguish every original runtime exit cause.
- `rejected site=... reason=...; no fallback`: fixed classes only; exit 86.

No seed, ring words, guest fields, PC or file payload is logged. The entropy
counter counts requests reaching the existing entropy phase. A successful boot
with count one establishes that the one request completed; failed attempts are
not reported as successful boots.

Parent's native plan: first cold boot to visible title, normal quit/exit zero;
second cold boot using the same new root to visible title, normal quit/exit zero.
Verify original inputs stayed unchanged, source-proven 64-byte record validity
and generation after exit, expected lifecycle events, no reject/abnormal runtime
exit, and normal title screenshots/control history. No card UI test is included.
The first run must begin with an empty new root. Existing user records are never
inputs to this experiment. Host tests also prove lock contention during life
and release after process exit. Actual filesystem semantics remain a native
observation; FAT/exFAT/handheld modes are not silently downgraded or chmodded.

## Build recipe

Read-only preflight:

```
python3 -B public/sfc-production-title-probe/build_o2.py --verify-only
```

Parent-reviewed fresh native build, without executing the game:

```
python3 -B public/sfc-production-title-probe/build_o2.py \
  --output private/sfc-production-title-native-o2-v1
```

The output must not already exist. Base is the frozen neutral native O2 v1.
There are two new source copies (main and shard122), eight freshly compiled host
TUs, ten compiles total, 31 removed prior host TUs, and 457 linked objects (447
reused). All 480 original source/object identities and prior dependency pins are
checked. Original per-TU compiler flags are preserved except O2/output/dependency
paths and stale public include paths; main keeps its original local include
search location. Actual closure is preprocessed and forbidden prototype headers
reject. Reused object/archive symbols must not define hidden SFC owners or refer
to old Session/card exports. Final binary symbols must contain the production
namespace and exclude old Session/endpoints/card/test-injection APIs.

Every new source copy has an exact reverse proof. No original source, object,
asset, seed or save is rewritten. Asset copies and protected inputs are verified
after linking. The builder never runs a game or requests entropy. It preserves
existing source notices rather than granting a new license to derived files.

## Tests

`sh public/sfc-production-title-probe/run_tests.sh` uses new temporary test roots,
read-only authenticated sources, and a compile-time injected deterministic
entropy function. O0/O2/ASan+UBSan each pass 261 checks: two cold processes,
entropy once, generation advance, held/released root lock, strict configuration,
source refusal before storage, every reject export, preboot notices, host reentry,
uncertain durability and entropy failure. Successful notices/exit check the full
ring remains unchanged. A separate production-branch object is compiled, never
run, and verified to export no test injection API. Four recipe tests cover exact
reversal, damaged/duplicate/already-transformed inputs, ordering, synthetic flag
exclusion and absence of guest-observation dependencies. All native execution
and real-entropy evidence remain pending the parent's bounded runs.
