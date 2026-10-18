# Owned checkpoint staging: concrete unconnected restore work

2026-10-18. Private prototype; no additional license grant. Existing upstream
files and notices are retained unchanged. This directory does not modify or
connect the game runtime, lift a save/rewind block, or modify any original save.

## What is implemented

1. `mdec_checkpoint_stage.h/.inc`: a prospective additive adapter for the exact
   pinned `mdec.c`. It reads the existing v2 MDEC payload, rejects active input
   commands and unsupported field domains, validates before allocation, owns
   a detached output FIFO, and commits using assignments only. Failed prepare
   leaves the live MDEC and output handle unchanged. Disposal after commit frees
   the replaced storage. This closes the MDEC **commit-time allocation** problem
   for this bounded device domain when eventually integrated into a correctly
   prepared whole-machine transaction.
2. `native_owner_stage.hpp/.cpp`: detached capture/prepare glue for the existing
   native owner wrapper and 624-byte codec. It retains exact RNG/counters/policy/
   retirement receipt while dropping dead raw, packet-selection, cleanup and
   commit caches. It refuses active owners and unsupported native terminals;
   the combined external-prepared fixture is explicitly not accepted.
3. Independent source-linked tests and [minimum connection plan](connection-plan.md).

`runtime_connection_ready` remains false. No whole-machine commit, scheduler
checkpoint, file writer or restore API is exposed. These components are useful
staging work, not a claim that ordinary trial save/resume now works.

## MDEC scope and ownership

The new adapter is an include fragment intended for the **end** of the pinned
`runtime/src/mdec.c`, where its private `MDECState` is available. Tests include
that original source followed by the fragment in one independent translation
unit. No source copy or live build was patched. The exact runtime source is
verified before tests; do not silently repin a later runtime revision.

Accepted payload: exact v2 prefix (340 bytes) plus its output FIFO. All integers
are read explicitly little-endian, without pointer casts or raw struct wire.
Checks include zero reserved fields; zero busy/input-full/expected/input count;
source-derived flags and current block; output size <= 8 MiB, multiple of 64,
position multiple of 4 and strictly inside nonempty output; bounded completed
input diagnostics; scale values in [-4096,4095]; finite decode age <= staged
clock; exact length with no trailing bytes. Reset values and ordinary generated
QUANT/SCALE/DECODE values are tested. This is a bounded field-domain validator,
not a proof of the entire historical command sequence or game checkpoint reachability.

Do not infer output format from the current command: a later direct command may
change flags while an earlier output FIFO remains. Pending output is copied
exactly; generated output is not replaced with a cold/reset template.

Prepare uses at most two allocations (opaque handle and nonempty output). No
live input buffer is needed for a quiescent candidate; the next ordinary command
reserves its own input using the existing runtime path. Old live input/output
storage is retained in the consumed handle until disposal. An abandoned handle
frees only its detached storage. Fault-injection allocator hooks must be libc
malloc/realloc/free-compatible, since subsequent runtime growth uses realloc
and disposal may free old runtime allocations. They are not arena hooks.

Commit requires a valid one-use handle, serialized host ownership, no callbacks,
all other sections already prepared, and the bundle clock already committed.
These are host programming preconditions, asserted in debug builds; invalid
host handles are not a supported bad-file input. No fallible legacy reader is
called during commit. The whole-machine coordinator must keep its monotonic
host lease outside the rewindable wire and prevent stale handle use.

MDEC trace history and `g_mdec_decode_count` remain outside the old payload, as
in the old reader. The latter affects frontend FMV/skip decisions, so presentation
reanchoring still needs explicit integration review. No claim covers active
MDEC command restore, arbitrary device states, or the other subsystems.

## Native owner scope

Capture requires a materialized exact-checkpoint attestation, inactive visual
scope, no native/publication/cleanup/restore context, inactive commit, absent
cleanup phase, and the codec's clean idle/terminal model validation. These
booleans do **not** prove a CPU/RAM boundary on their own.

Prepare decodes against independently trusted exact profile/source/rules/map/
cleanup/implementation identities. It accepts native idle, two-owned-complete,
or owned enemy death under the post-enemy profile with its retirement receipt.
The mixed profile has no such receipt and its death terminal is refused too. Allied first-kill and
reference-death terminals are refused. The output is a fresh wrapper; inactive
old admission caches are deliberately not serialized. A successful result is
not permission to replace a live owner until the machine transaction is ready.

This adapter preserves the current narrow native profiles. It does not turn
their fixed actors or two-encounter limit into the product lifecycle. It does
not add an external-fixture terminal schema, seed fallback, or memcard coupling.

## Validation

Run `sh public/sfc-owned-checkpoint-stage/run_tests.sh` from the project root.
Tests compile only an independent subsystem executable and a pure title-value
executable. They never start the game or read a real save, ROM or SPU state.

- MDEC: 34,814 checks in each of O0, O2 and ASan+UBSan. Real source writer/reader
  comparison, ordinary command-generated nonreset FIFO/tables, empty/pending
  FIFO, both allocation failures, abandoned handles, immutable ownership,
  unaligned input, malformed lengths/fields and 4,096 mutations.
- Native owner: 540,465 checks in each mode. Every even RNG pointer, 1,024 next
  draws per accepted fixture, supported terminal receipts, inactive cache drop,
  active/boundary/source/profile rejection, truncation/mutation, and unchanged
  output on failure.
- Independent read-only reviews found no remaining must-fix in these adapters.
- Two existing C-source warnings are locally suppressed around the included
  upstream `mdec.c` only; new adapter/test code retains strict warnings.
- LeakSanitizer is disabled; AddressSanitizer and UndefinedBehaviorSanitizer are
  enabled. This is an x86-64 run, not hardware big-endian validation.

See `tests.log`, `validation.json`, and `source-evidence.json`. The supplied
source hashes are dependencies of a future implementation identity, not an
already-selected product save compatibility key.
