# Minimum shared save boundary and runtime connection delta

2026-10-18. Design plus the two independent staging components in this directory.
No runtime connection or new gameplay observation has been performed.

## First decision: separate current owners from the product lifecycle

The current SFC+Square combined build imports `sfc-owned-trial/prepare_owned_source.py`
from `owned-visual-integration-v1/prepare_combined.py:61`. Its underlying profile
is `external_prepared_two_normal_nonlethal_v1`, with wrapper stage 0 before the
one exchange and stage 9 after commit. Its owner is then idle with ticket 1;
the wrapper still prevents another admission. This is not native cleanup completion.

The native lethal model supplies a token-bound cleanup witness and is the better
starting point for a reusable ownership lifecycle, but its fixed actors, two-owned
limit, optional single reference follow-up and narrowed battle arithmetic remain
experimental policies. Preserve their identities; do not quietly enlarge them.

Product convergence should be a separately reviewed reusable owner:

1. Trusted source/build/profile preparation is independent of seeding.
2. A cold boot initializes one authoritative RNG once under an explicit product
   seed policy. The existing explicit fixture remains a test input, never the
   product default.
3. Admission/publication/original game commit/causal cleanup are one transaction.
   Active phases stay unsavable for this first feature.
4. Completed ordinary transactions return to reusable idle; a real supported
   terminal records its disposition. Trial exhaustion is separate trial policy,
   not a permanent product terminal.
5. Whole-machine restore stages exact saved RNG and owner state, without selecting
   another fixture, reseeding, drawing, or replaying guest side effects.
6. Normal memory-card save/load retains the current boot RNG. Future next-boot
   seed persistence is separate from both card progress and exact snapshots.

The current reviewed arithmetic/admission coverage is insufficient to implement
that generalized product owner here. This design does not advertise it as done.

## One common checkpoint-provider contract

A future provider must establish all of the following for capture **and the
current load destination**, under one serialized immutable ownership scope:

- Exact immutable source/build/policy identity, initialized authoritative RNG.
- Idle or explicitly supported terminal; no active token, publication, commit,
  cleanup, restore or visual suppression scope.
- No native/mod host call stack; materialized CPU registers.
- Exact independently source-qualified dispatcher PC and matching RAM/code/title
  shape; compatible host execution/configuration modes.
- Host generation/lease that invalidates outstanding work on every restore. This
  generation is not restored from the title's last_epoch, which may rewind.

Relevant host functions include `psx_irq_resume_context_snapshot_safe_at(pc)`,
`psx_snapshot_host_call_depth()`, `psx_mod_function_entry_active()`, and
`srw_visual_skip_host_active()`. They are necessary predicates, not sufficient
proof. `psx_is_dispatchable` is only a broad stub in the reviewed source.

### Candidate boundary distinction

Native: `runtime_owner.cpp::commit_finish` reaches awaiting_cleanup only.
`cleanup_guard.cpp:250–263` creates the final witness at the outer VM pop/decode;
`runtime_owner.cpp::complete_cleanup` consumes it and clears the cleanup state.
`trial_model.cpp:285–288` clears active transaction data. The bridge performs
this while its `Scope` is still active. The earliest candidate remains the
scheduler re-entry at **0x80069AD4 after the hook/native function returned**.
That entry must be proved materialized and resumable. A poll inside the hook is
unsafe; ordinary throttled IRQ polling does not guarantee observing that PC.

Combined external: its stage 9 transition is inserted before return to
**0x80093528**, followed by visual normal-end notification. This is an earlier,
different boundary with no native cleanup witness. Do not pretend it is the
native checkpoint or use the native preflight as its validator.

Initial native terminal allowance remains `two_owned_complete` and
`owned_death` with verified enemy retirement. Unsupported reference/allied
terminals remain refused even when the generic codec can represent them.

## Concrete minimal source changes, not yet applied

1. `sfc-owned-lethal-trial/runtime_bridge.cpp::load`: split trusted source/BOOT
   preparation from cold fixture initialization. A restore path must never call
   lazy load in a way that reinitializes RNG. Add a narrow provider query/capture/
   prepare/commit boundary and use the detached wrapper adapter here.
2. `prepare_lethal_source.py` plus scheduler safe-entry code: materialize the exact
   post-cleanup checkpoint after the bridge Scope returns and service a queued
   checkpoint request there. Preserve original return/IRQ semantics. This needs
   an additive source build and runtime boundary proof within the already
   authorized Linux implementation/testing scope. No new permission gate is
   implied for same-pin self-authored changes or ordinary save verification.
3. `boot_state.c::boot_state_save_to`: retain existing wire section serialization,
   but capture one title section within the same ownership lease; add an SFC-only
   outer version/build gate and critical mandatory title section. Generic v9
   readers must reject rather than ignore title state.
4. `boot_state.c::boot_state_load_buffer/apply_section`: build an owned immutable
   prepared bundle. Parse/validate every accepted section and CPU/RAM/title
   relation before mutation; stage all resources. Apply in dependency order,
   CLOCK before MDEC/CD/SPU/timing. Do not invoke the generic fallible loader as
   the commit step and do not rely on rollback.
5. `mdec.c`: append the staged adapter in this directory, declare its small API,
   and replace the strict path's call to `mdec_snapshot_read` with prepare before
   mutation and assignment-only commit. Legacy APIs remain unchanged. This is
   the concrete tested reduction of one accepted-path allocation blocker.
6. `boot_state.c` VRAM/DIRTY apply branches: prepare aligned native-endian VRAM
   and decoded dirty words before mutation, then use their no-allocation apply
   paths. LE's existing possibly unaligned cast is not a portable alternative.
7. `savestate.c::savestate_poll` and the buffer/rewind API boundary: an explicitly
   selected strict provider path must enforce eligibility at the shared entry,
   not only the UI. Preserve generic title-blocked behavior. Do not temporarily
   clear the global latch to use the old loader.
8. Save file commit: serialize completely before opening the destination, then
   write a distinct temporary file, fsync, atomically replace an authorized
   checkpoint destination and sync its directory. Preserve original bootstrap
   `.pst`, `.mcd`, sources and existing working binary. Failed directory sync
   after rename is uncertain durability, not an unchanged-file claim.
9. After canonical commit, invalidate old host work/leases and reanchor derived
   audio/video/timing/UI state under its existing lock/order rules. Canonical CD
   input must be restored, not discarded cosmetically.

The blocker setters have side effects: `savestate_set_title_blocked(1)` cancels
pending/deferred operations and frees a pending load blob (`savestate.c:199–207`);
`psx_rewind_set_title_blocked(1)` drops capture and closes rewind
(`psx_rewind.c:612–622`). Bridges require those lifetime latches after admission.
An explicit persistence-capable route must replace that assertion with a proved
provider contract; deleting it or briefly toggling it is not sufficient.

## Remaining restore blockers on the accepted path

- Existing `sfc-snapshot-preflight` accepts synthetic cold/reset device payloads
  and native checkpoint shapes only. It must remain labelled as such. A useful
  gameplay checkpoint needs a new exact profile with actual reachable device
  states. No new guest observation was authorized or added here.
- GPU parser, SPU bank/index/mode, DMA phase/index, CD FIFO, SIO transfer/config,
  CPU timing and clock arithmetic require shared pure validation for the accepted
  state range. Reject unsupported cases before mutation.
- CDROM pending/live volume matrices are omitted by the current snapshot writer.
  They affect future audio. Either persist them in an explicitly versioned exact
  source payload or prove/exclude all unrepresented states; a reset-shaped blob
  alone does not prove the live values. This cannot be solved by clearing CD input.
- MDEC active input restore is still excluded. The new adapter handles quiescent
  state only, with pending output retained. It does not establish a whole-machine
  safe point, nor restore frontend FMV observation counters.
- SIO multitap/host layout, MODMEM/render-pass, overlays/COSIM/PGXP, custom audio,
  non-unit guest-cycle scale and unsupported optional sections remain excluded
  unless separately staged and validated.
- Exact source/profile authentication, scheduler continuation, resource failures,
  post-apply host refresh, atomic separate-destination file commit and RNG
  continuation must all pass real additive-build tests before enabling trial UI.

Stopping point: independent MDEC and owner staging is implemented and tested;
shared runtime connection is not. The next scoped runtime effort should prove
one useful native idle checkpoint and stage its accepted hardware domain, rather
than widening the synthetic whitelist or productizing the external fixture.
