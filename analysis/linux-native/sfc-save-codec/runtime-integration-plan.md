# Minimal safe runtime connection: design and blocking source findings

2026-10-18. **Read-only design; not an implementation or runtime validation.**
Reviewed runtime commit `53a057f548cd1f93f1b4d8300caaeded72f4160d` and the current
public lethal-trial bridge/owner/cleanup model. The separately cited main.cpp
startup wiring is from the existing working copy, whose hash differs from that
commit; all other reviewed runtime files match the pinned blobs. Source identities and exact
review spans are recorded in `integration-source-review.json`. No game, runtime
or integration test was executed; no existing source, snapshot or card was
changed. This is an addition to the codec's [README](README.md).

## Decision

Do not remove the existing lifetime savestate/rewind blocks. The 624-byte codec
is ready for an outer preflight implementation, but the present whole-machine
loader is **not sufficient to promise rejection without machine mutation**.
It has concrete reader/validator mismatches, pass-2 allocations and post-apply
resume checks. The **accepted path of the chosen checkpoint profile** must close
those gaps before it can enable restore. This is not a request to repair every
snapshot subsystem now or to expand the current main-line completion scope.
The codec remains unconnected; implementation scope is a later parent decision.

The smallest defensible first runtime feature is a **limited post-cleanup
checkpoint**, not arbitrary-time savestates or active-combat rewind:

- Static native, offline, 2 MiB RAM, the exact pinned native SFC policy and
  code/source configuration. Keep overlays, COSIM/PGXP, render-pass replay,
  netplay/rollback, custom MODMEM arenas and private/custom-bank audio excluded.
  These restrictions need actual activation and staged-input checks.
- Model phase idle or an actually supported native terminal, with no active
  native call, cleanup guard, guest publication or restore.
- First staged resume candidate: the original CPS dispatch target
  **0x80069AD4**, immediately after the verified outer cleanup decode and after
  the bridge `Scope` has returned. Require the corresponding source-qualified
  CPU/RAM checkpoint shape before capture and restore.
- A new critical outer title section and explicit reader/version/build gate.
  Exactly the same serializer/preflight is used for disk checkpoints and a
  future limited checkpoint-rewind ring.
- No ordinary memory-card coupling. Ordinary `.mcd` load/import/rebind retains
  the initialized current-boot RNG as already documented. A title-section load
  must never occur as a side effect of an ordinary slot load.

This PC is a source-grounded **candidate**, not an approved live resume point.
The existing prepare script verifies that `0x80069AD4` has its own dispatch
owner (`prepare_lethal_source.py:109–110,141–179`). `cleanup_guard.cpp:250–263`
verifies VM depth 5, operand `0x800173B2`, decoded opcode `0x82`, the frame and
cleanup facts immediately before completion. The hook is inserted before the
original interrupt check and CPS jump, so taking a snapshot *inside* that hook
would still retain an active native callback. A runtime test must prove the
materialized registers, scheduler entry, timing and next instruction at the
later boundary. Existing interrupt polling may be throttled and miss this
exact PC; do not promise a queued save will be serviced without a proven
scheduler-level checkpoint poll.

The current pure codec permits more model terminals than the live adapter.
The initial runtime provider must continue rejecting allied first-kill and
reference-death terminals until their actual runtime cleanup is implemented.
In particular, successful codec staging is not permission to admit a
`fixed_actor_lost_in_reference` or non-retired `owned_death` runtime snapshot.

## Scope split: what a later limited connection actually needs

A. **Connection-specific essentials:** activation-time identities, unique critical
title section/old-reader gate, a source-proven post-return checkpoint, current
load-boundary exclusion, staged CPU/RAM/title relationships, a non-failing owner
commit, and preserving original inputs/destination files. These are intrinsic to
connecting this codec and cannot be replaced by a successful codec round-trip.

B. **Conditions on the accepted strict-profile restore path:** every section the
limited checkpoint accepts must pass all fallible checks before mutation, with
resources already available. Satisfy these in a small SFC-specific preflight /
prepared-bundle route where possible. Reject or defer unsupported device states
before touching live state rather than making all legacy readers universally
more capable. Examples: require a supported GPU command phase, no active GPU DMA
linked-list prepass, no in-flight MDEC command unless detached capacity is
prepared, no unsupported SIO/card-transfer phase, and ordinary audio banks only.
These restrictions must be verified on the eventual checkpoint fixture; if they
exclude all useful checkpoints, stop and rescope instead of relaxing them silently.

C. **Existing general defects / excluded modes:** legacy arbitrary-section order,
legacy optional-section defaults, custom-bank/private audio, MODMEM render-pass
journal behavior, broad cross-title dispatchability and general netplay restore
are separate backlog items. They do not require general fixes for this plan if
the strict route demonstrably cannot enter them. The optional-reason header bug
can be avoided initially with a strict independent header result plus a real
diagnostic buffer; repairing the public API remains a separate general fix.
The generic old writer need not be changed if the new checkpoint writer uses a
separate atomic destination path. Do not alter ordinary `.mcd` persistence.

The source findings below distinguish why a generic call-through is insufficient.
They are evidence for selecting and testing B's accepted input domain, **not an
instruction to start a runtime-wide hardening project**. No such implementation
is included or authorized by this document. A future formal resume still needs
fail-before-mutation within its declared domain; unsafe rollback is never success.

## 1. Verified gaps in the existing generic loader

These are concrete source findings, not speculative reasons to disable a
working codec. The table lists generic behavior. A later strict implementation
may address an applicable row through preflight, detached preparation or an
explicit unsupported-state rejection, without changing unrelated callers. This
is not an exhaustive hardware-state audit or a list of work performed here.

| Area | Source and current behavior | Required before SFC enablement |
| --- | --- | --- |
| SPU reader mismatch | `boot_state.c:863` checks length only. `spu.c:1913–1920` rejects sample/pending bank >=32 after writing voice fields; `2024–2027` rejects private mode >3 after earlier mutations. | A non-mutating SPU decoder/validator must match every reader condition. The initial no-custom-audio profile additionally rejects any nonzero sample/pending bank and private-bank layout. |
| SPU CD queue mismatch | `boot_state.c:879` checks only `len>=4` and divisibility. `spu.c:516–520` also checks frame count <=352800 and `len==4+4*n`. | Put these checks in shared pass-1 validation, with overflow-safe arithmetic. |
| DMA reader mismatch | `boot_state.c:866` checks length only. `dma.c:1550–1562,1591–1614` rejects linked-list payload_index > word_count or an unknown phase after prior DMA fields were overwritten. | Decode DMA into a detached value or use the same pure parser for validation; validate derived indexes and active-state consistency too. |
| MDEC fallible apply | `mdec.c:1163–1213` overwrites scalar/array state before two `realloc`-backed capacity checks. Its own validator comment acknowledges this exception. | Prepare detached input/output storage before commit; a failed second allocation must not alter live state or the first live pointer. Stage capacity for the validated in-flight command, not merely the currently filled input count. |
| DIRTY allocation | `boot_state.c:764–781` allocates a native word array during pass 2. | Prepare the converted bitmap in pass 1, or expose a validated no-allocation LE apply routine. |
| BE VRAM allocation | `boot_state.c:727–747` allocates host-endian VRAM after CPU/RAM may already have changed. LE also casts possibly unaligned section bytes to u16. | Stage aligned native VRAM before commit on every host. Preserve portable wire; do not infer alignment from a compressed/uncompressed section pointer. |
| MODMEM journal | `memory.c:91–106,1887–1907` may allocate journal pages during restore when a render pass is active, and can return failure. | Initial profile rejects render-pass activity and custom arenas. General support requires detached journal preparation, not globally disabling the existing rollback journal. |
| CPU timing indexes | `boot_state.c:878,799–800` validates only 48-byte length and accepts arbitrary read_absorb_which/ld_which_t; `psx_cyc.h:205–206,241–244` uses them as indexes into 33 entries. | Validate index domains and timing fields before commit; check clock+remaining-time overflow. |
| Outer sections | `boot_state.c:1098–1108` rejects only duplicate GAME_START, does not require end-of-file consumption, and applies other duplicates/file order literally. | Strict SFC snapshots require unique complete sections, exact framing/no trailing bytes, and dependency-correct canonical apply order. CLOCK must precede consumers such as SPU, CDROM, MDEC and CPUTIM. |
| Optional legacy omissions | Current required-mask omits ICACHE, CPUTIM, SPUCD and GCS; some omissions retain old host timing/cache state. | SFC v10 snapshots require every section needed by the selected build, including ICACHE, CPUTIM and SPUCD; require GCS iff configured, or freeze scale=1 and reject it. Do not silently use legacy absence defaults. |
| Post-apply PC refusal | `savestate.c:998–1045` holds a best-effort rollback, but still applies if backup failed and ignores rollback failure. `psx_rewind.c:543–546` refuses a bad PC after applying with no rollback. | Staged CPU/RAM resume validation must precede all mutation; the strict path must not depend on serialization/rollback succeeding after an error. |
| Dispatchability stub | `traps.c:89–98` only rejects zero and one sentinel; it does not prove a registered re-enterable block. | Use a source-verified exact checkpoint allowlist/dispatch entry and staged code proof for the first profile; do not call the stub an actual dispatchability validator. |
| Header-only API | `boot_state.c:943–995` reports most mismatch failures through optional `reason`, then decides success from that text. A NULL/zero/tiny reason can conceal mismatches. | Track rejection in an independent boolean; reason text must be diagnostic only. Existing load supplies a 256-byte buffer, but new provider checks must not rely on that accident. |

Additional **existing general reader safety issues** were found beyond return-
value atomicity. For a limited connection, validate or exclude the corresponding
accepted states in its own preflight; global repairs are outside this deliverable:

- GPU `gp0_words_collected/needed` are restored without bounds
  (`gpu.c:7887–7889`); the command path later indexes `gp0_cmd_buf`
  (`7555–7558`). Validate the complete parser state and buffer bounds.
- SPU also accepts a negative `sample_idx` (`spu.c:1926–1931`); it can bypass
  the >=28 decode guard and reach interpolation with an invalid previous-sample
  index (`897,941–944`; `spu_gauss.h:89–91`). The supported representation is
  0..28; a strict preflight must not accept arbitrary signed values.
- CDROM extension validation does not validate the legacy FIFO prefix
  (`cdrom.c:3491–3519`). Restored response/parameter indexes and counts are
  subsequently used for array access (`2922–2923,2968–2969`).
- SIO's validation is length-only (`sio.c:3221–3234`), while a restored memcard
  transfer index is used to access the 128-byte `mc_data` array
  (`1852–1854,1885–1895`). Validate phase/index and protocol relationships.
- MDEC's in-flight `expected_halfwords` can exceed the allocation based only on
  `input_count`. Later guest writes/DMA fill to the expected count
  (`mdec.c:757–763,917–929`). Validate command/count limits and stage at least
  `max(input_count, expected_halfwords)` where that command can receive data.

A checkpoint-PC restriction does not prove these device payloads are safe.
Never accept malformed hardware state on the theory that the SFC section is
valid or that a file was originally generated by this program.

## 2. Provider lifecycle and exact compatibility

Add a narrow optional C ABI provider, disabled for other titles. Illustrative
new interfaces are `title_state_capture`, `title_state_prepare_bundle`,
`title_state_commit_prepared`, and a query for current capture/load eligibility.
These are proposed names, not existing symbols. C++ model values remain behind
the adapter; only explicit wire and opaque host staging handles cross the C ABI.
No host handle goes into the file. A feature-disabled provider can be wired and
tested before any runtime block is relaxed.

Register the provider and immutable expected identity before snapshot headers
are accepted. Split `runtime_bridge.cpp::load` into source/configuration
preparation and owner initialization. The current lazy function reads ROM,
BOOT and fixture and initializes RNG on first admission (`128–144`); invoking
it from decode would perform I/O and potentially reseed during restore.

Separate startup paths:

1. Cold start prepares trusted source/configuration, then initializes the owner
   once under the explicitly chosen seed policy. The present fixture is still
   experimental, not a product seed policy.
2. SFC whole-machine load prepares trusted source/configuration without drawing
   or selecting a replacement ring. It stages the incoming initialized owner
   and publishes it only with a successful machine commit.
3. Existing pre-owner PS1 `.pst` bootstrap files are not SFC snapshots. If the
   experiment still needs one, use an explicit one-time bootstrap path in an
   inactive/paused setup state and a separate destination. Do not make
   "missing title section means fresh RNG" a fallback in normal SFC restore.
   No automatic migration or new bootstrap authorization is provided here.

Expected identity includes the exact source, rules policy, mapping, cleanup
trace and an implementation digest covering codec, adapter, code generation,
execution profile, relevant native-source/acceleration implementation and
omitted-cache semantics. Trusted BOOT/static data remain preloaded read-only.
Comparing incoming hashes to one another is not a source trust check.

The new outer critical tag can be `0x16` only after checking allocation at
implementation time; it is unused in this reviewed header. Emit a coordinated
SFC-only version 10 and accept it only with this provider/build compatibility.
Old v9 readers then reject at the header rather than skipping required state.
Keep existing BIOS, entry PC, codegen hash, ABI, implementation key and
layout/execution-cookie checks. Use a new `PSX_SAVESTATE_IMPL_TAG`; an explicit
version gate is still needed because a small XOR key is not a universal
old-reader exclusion guarantee. Non-SFC writers may remain v9 and keep their
existing compatibility policy.

Use a separate SFC checkpoint namespace/directory. Never overwrite the pinned
original PS1 `.pst`, raw `.mcd`, source ROM/BOOT, existing source shards or a
prior working binary as part of this connection. New builds use additive,
manifest-checked source copies; reversing injected spans must recover the
original source bytes, as the current prepare script already verifies.

## 3. Capture at one verified boundary

`runtime_bridge.cpp::backend` currently asserts that both lifetime blocks stay
set after any admission (`156`); `srw_sfc_lethal_admit` sets them (`190–193`).
These checks must not simply be deleted. Replace them only in a separately
selected, verified persistence-capable build with a state-aware provider
contract, retaining fail-closed behavior for the existing experiment.

The future eligibility predicate must establish all of these:

- Exact provider initialized and profile immutable; owner validation passes.
- Model idle/allowed terminal; cleanup state absent; commit inactive; bridge
  `busy` clear; no publish or restore in progress.
- Existing mod-callback/host-call and interpreter safe-context checks pass.
  A native model phase alone says nothing about native C++ stack state.
- Current registers are materialized and correspond to the exact checkpoint
  target; register zero, stack/caller, VM depth/operand/opcode and pinned code
  checks pass. Reject unsupported current hardware/renderer/runtime modes.
- No concurrent mutation while the title and machine sections are collected.

Keep safety checking at the shared serializer as well as request/UI paths, so
raw-buffer and rewind callers cannot bypass it. `boot_state_save_to` currently
flushes deferred cycles and services devices before writing (`422–437`).
Perform initial eligibility checks before I/O, canonicalize at the supported
boundary, then capture title bytes **once** beside the machine data under the
same exclusion scope. Recheck that no title epoch/phase changed while servicing
devices. The title writer must not initialize, advance RNG or call guest code.

Capture failure does not overwrite an existing file. Current canonicalization
may materialize deferred device timing; do not claim byte-for-byte unchanged
host timing internals after an attempted save. The stronger unchanged-machine
contract below applies to rejected **loads**; rejected title capture itself
must leave title RNG/ownership unchanged.

For the first PC-limited feature, keep ordinary capture requests pending only
until a proven eligible checkpoint, with an honest unavailable/deferred result
when none occurs. Rewind may store these checkpoints, not arbitrary frame
history. Do not advertise full continuous rewind without additional boundaries.

## 4. Three-stage load transaction

### A. Acquire and prepare, no live mutation

Freeze emulation at a verified safe **current** load boundary. Check it even
when the incoming state is idle. Active current combat, cleanup or native
publication must not be replaced by an apparently safe incoming snapshot.
A cold-start inactive owner can be a separate explicitly defined setup case.

Parse the header with an independent failure flag. Frame/inflate the entire
input into owned staging memory and enforce exact end consumption, bounded
aggregate allocation and section uniqueness. In strict SFC mode, reject unknown
outer sections, wrong schema/flags and unimplemented optional features. Require
CPU, RAM, all selected hardware/timing sections and exactly one title section.
Reject a null CPU destination before any mutation.

Decode and validate the accepted module layouts into detached prepared values,
with shared parsers where practical. A strict-profile preflight may reject a
layout/state it cannot prove safe instead of refactoring that module now.
Prepare aligned VRAM, native dirty-bitmap words and any required detached MDEC
input/output buffers. Do not call live `realloc` helpers
while claiming failure leaves live objects untouched. The module preparation
API should transfer prepared storage by no-throw swap at commit, and free old
storage only after successful bundle publication. Retain existing MODMEM
journaling for other modes; this initial profile rejects those modes.

### B. Validate the complete staged bundle

Call the codec with activation-time `Expected`, then `stage_native`. Validate
against staged CPU/RAM/dirty bitmap, never `memory_get_ram_ptr()` or the
pre-load live native-text registry:

- CPU target is the exact verified CPS checkpoint; opcode/dispatch-source bytes
  match the pinned implementation and no dirty native semantic range is
  substituted. Replace the generic sentinel-only dispatch test for this path.
- `GAME_START` is present and true. VM stack depth, operand/opcode and frame
  match the completed cleanup checkpoint. No active transaction can be
  inferred or reconstructed from result flags alone.
- Source/static table roots, copied immutable title code and supported mapping
  agree with the independently loaded source. Refactor the read-only parts of
  current `backend` into staged-memory readers; calling it unchanged would
  accidentally check live RAM and live dirty state.
- Fixed actors and death/removal shape are appropriate to the staged native
  terminal and profile. For a retirement receipt, compare staged root words to
  all three receipt roots; check unit row/link/status, retired unit marker,
  robot/pilot cleared IDs, robot HP zero, and surviving fixed actor identity/HP.
  Repeat the semantic facts used by `cleanup_guard.cpp:72–100`; do not pretend
  those facts reproduce the past causal trace. The receipt is the retained
  value from the successful producer, not a newly fabricated witness.
- Post-death-reference completion preserves the same removed enemy and current
  after-RNG, and cannot reopen a consumed reference permission.
- Every accepted hardware field used as an enum, array index, length or derived
  capacity is in domain and module relationships are valid; unsupported device
  shapes are rejected by the strict profile. All allocations have already
  succeeded. Exact source/profile matching is not a substitute for this step.

If any check fails, destroy only detached staging. CPU, RAM, RNG, model,
receipt, guest-device state, current rewind history and ordinary-card bytes
remain unchanged. Request/error UI bookkeeping may report the refusal.

### C. Non-failing commit and scheduler handoff

Under one no-yield/no-callback emulation-thread commit scope, install prepared
machine values in a fixed dependency order, then install a fresh runtime owner
containing the staged model and retirement receipt. The inactive raw capture,
raw seal, selected-weapon cache, commit proof and cleanup guard start empty.
This normalization is justified only by the audited next-admission overwrite
rules and is part of the implementation compatibility key.

Reset stale bridge tokens, pending native leases and other audited timeline
caches without I/O or allocations. Keep immutable verified source/BOOT caches.
Do not change a busy flag underneath an active callback. Title commit must be
non-failing; never return a normal "load failed" after partial publication.
Any module still capable of failure blocks enablement, rather than relying on
best-effort rollback or falling back to PS1 arithmetic.

Treat CPUTIM/SPUCD "restored" flags as part of this transaction; failed
preparation must not change global flags, and accepted strict snapshots must not
inherit flags from a previous attempt. Existing absence/default behavior stays
outside the strict profile.

Only after the full commit may the runtime rebase timing/IRQ latches, update
renderer/audio presentation, prune later rewind entries, report success and
transfer to the scheduler. Audit existing `cdrom_accelerate_after_savestate`
separately: it intentionally modifies pending CD timing and must not be called
an exact captured-machine replay. Preserve original behavior outside this
profile; do not quietly remove it globally. Presentation failures after a
successful machine commit must not be reported as an unchanged rejected load.

## 5. Concrete implementation targets

| File / function | Minimal responsibility |
| --- | --- |
| `runtime/include/boot_state.h` | Reserve reviewed critical tag; SFC v10 rule; opaque prepared-bundle/provider API; keep legacy writer policy explicit. |
| `runtime/src/boot_state.c::boot_state_check_buffer` or strict equivalent | Independent boolean acceptance and every compatibility check; generic optional-diagnostic API repair can be a separate patch. |
| `boot_state_save_to`, disk/raw wrappers | Shared boundary/provider gate; one captured title buffer; conditional version/section count; no title mutation. |
| `boot_state_load_buffer`, `validate_section`, `apply_section` | Refactor framing/prepare/bundle-validation/commit; strict duplicate/order/completeness checks; prepared resources; mandatory title application only in non-failing commit. |
| Strict preflight helpers; selected `spu.c` / `dma.c` / `mdec.c` seams only if necessary | Validate the accepted layouts, reject unimplemented states, detach necessary fallible resources. General reader hardening remains separate. |
| `savestate.c::savestate_poll`, request/blob paths | Defer both save and load to supported current boundaries; consume common preflight result; remove strict-profile dependence on best-effort rollback; notify only after true commit. |
| `psx_rewind.c::do_capture`, `do_load`, `poll` | Same provider/preflight and supported checkpoint restriction; never apply before PC validation; prune history only on commit. |
| `interrupts.c` / scheduler dispatch seam | Reuse host-call/mod-callback exclusion; add a proven post-return checkpoint poll where required. Do not infer safety from elapsed frames or model phase. |
| `runtime_bridge.cpp::{load,backend,Scope,call}` | Split source preparation/init/restore; immutable expected binding; safe capture and detached-stage commit wrappers; retain current lifetime blocks in unconnected builds. |
| `runtime_owner.*`, `cleanup_guard.*` | Add pure staged-memory boundary/removal validation if needed; preserve current causal guards and publication ownership. No fake cleanup witness or active resume. |
| `prepare_lethal_source.py` / isolated build manifest | Additive, reversible source integration; new implementation identity; prove original instruction/stores and input source hashes unchanged. |

Raw callers include `netplay_snap_ring.c`, `psx_netplay_rb.c`, `psx_selfcheck.c`,
rewind and savestate. Enforce the provider at the common load/save layer so none
can restore an SFC owner-less bundle accidentally. Netplay and rollback remain
unsupported in this first profile rather than becoming silently allowed because
the raw API exists. `boot_state_trigger_capture` must also respect provider
activation/capture policy.

## 6. Atomic file replacement and original preservation

`boot_state_save` currently truncates with `fopen(path,"wb")` before validating
or serializing, ignores `fclose` status, and removes the destination on failure
(`boot_state.c:575–587`). `savestate_write_slot` likewise directly overwrites
(`savestate.c:707–743`). Connecting a safe title encoder does not repair this.

For the new checkpoint namespace, first prepare the complete immutable buffer,
then create a unique same-directory temporary with exclusive creation. Check
all writes, flush, file synchronization and close before atomic replacement.
Check/record directory synchronization afterward. Never follow a guessed source
path or write back into the original imported snapshot or card directory entry.

Before rename, any failure leaves the previous checkpoint untouched and removes
only the newly created temporary. After successful rename, a directory-sync
failure is a **committed but durability-uncertain** result; it cannot truthfully
be reported as "failed, old file unchanged." Define that status explicitly.
Preserve ordinary `.mcd` handling and existing source backups. No durability
claim is made for power loss until the actual filesystem path is tested.

## 7. Required acceptance tests before unblocking

1. Real module validators, not only permissive stubs: corrupt SPU banks/private
   modes, SPUCD count, DMA linked-list fields, CPUTIM indexes, GPU/CDROM/SIO
   indexes, MDEC in-flight count/capacity, and every critical-section tail.
2. Duplicate CPU/RAM/CLOCK/CPUTIM/title sections; swapped dependency order;
   unknown tags/flags; trailing bytes; missing title/timing/queue sections;
   schema/source/profile/build mismatch; legacy file rejected in active SFC mode.
3. Failure injection at every allocation/inflate/prepare step, including second
   MDEC allocation. Assert all authoritative machine and title data unchanged.
   Prove that commit performs no fallible allocation or rejecting parser step.
4. Unsafe **current** load boundary and unsafe incoming phase rejected separately:
   admission, partial publish, original commit, cleanup, nested host/mod callback,
   renderer/DMA replay, wrong PC, dirty semantic code and wrong staged roots.
5. Default/other-title behavior remains unchanged. Raw callers and optional
   diagnostics cannot bypass title or header checks. Null/tiny reason tests.
6. Synthetic whole-bundle O0/O2/ASan+UBSan, unaligned input and virtual-BE staging;
   source hashes checked before/after. The present codec's 51,600 checks are
   necessary but are not these outer-loader tests.
7. Authorized future private runtime tests: checkpoint after first owned cleanup,
   run ahead, load, confirm exact retained ring/counters and same next encounter;
   terminal enemy removal before/after the one reference; replay permission
   consumed once; second rejection preserves current machine. Repeat x86 and
   ARM64. No new guest-value logging is required; use bounded outcome events,
   visible gameplay and private byte comparisons where authorized.
8. Verify the scheduler actually leaves the callback and re-enters 0x80069AD4
   with canonical CPU/RAM/device state. Only then enable that boundary. A
   decoded detached object or successful menu message is not completion.
9. File-write failure injection keeps original/card inputs and previous slot
   hashes unchanged before replacement; crash/durability statuses are honest.

Until all applicable gates pass, the correct feature status remains: **portable
SFC title codec implemented; runtime snapshot/rewind connection blocked and
unchanged**. More permissive phases/PCs require a new reviewed contract, not a
boolean override.
