# Visual skip scope recovery v1

This is a **new, explicitly versioned, private-use host-only coordinator**. It
reconstructs the API used by the retained `visual-skip-runtime-v4` and
`visual-skip-game-recipe-v6` sources. It is not the missing historical
`visual-skip-scope` source and does not claim its historical hashes or exact
undocumented behavior. No third-party license grant is made for this new code.
All existing notices and legacy preparation pins remain untouched.

## Scope and integration boundary

The coordinator only decides whether an already-proven, single-battle output
scope may be admitted and when its exact normal tail has been reached. It does
not execute or mutate a guest, read a ROM, change cycles, skip original guest
animation/cleanup instructions, alter battle results, or manipulate host audio
or rendering. It has no callbacks, allocation, I/O, or external dependencies.

The existing decoder remains responsible for proving the input packet, native
code validity, menu/VM route, battle ownership, saved-register restoration, and
original normal-tail boundary. The existing host scope remains responsible for
capability checks and immediate output cleanup. Calls are serialized on the
emulation thread with no guest re-entry between preflight and acceptance.

This directory must be selected explicitly as a **new preparation/build input**.
Do not replace an old pin, copy it over the missing historical path, or label a
result as the old source. The compatible filenames are intentional include/API
contracts, not a source-identity claim.

## API contract

Namespace: `srw3::visual_skip`; language: C++17.

- `Context { epoch, battle, prompt }` and `Lease { context, serial }` have exact
  equality operators. Context values and lease serials must be nonzero.
- `Capability` accepts only software SDL2, 4:3, supported input, with all nine
  conflicting mode flags false. Unknown renderer values fail closed.
- `Sample` carries matching raw/mapped generations, native PS1 active-low words,
  the separate game-command synthetic value, and three explicit validity flags.
  The default word is released `0xffff`; the only accepted press is Square alone
  `0x7fff`. No physical-input provenance is inferred or required.
- `restore(epoch)` initializes or replaces a strictly newer timeline. A valid
  restore clears all input, pending request, active/commit state and consumed
  state. Epoch mismatch never preempts the current timeline.
- `open_prompt(context)` requires a new prompt identity and monotonic battle
  ownership. A consumed battle cannot be reopened. New prompts discard the arm;
  input-generation high-water marks survive across prompts in the same epoch.
- `sample(sample)` can create one request only after a valid complete all-button
  release followed by a fresh Square-only packet. Invalid, stale, mismatched,
  ineligible, synthetic, remapped, out-of-range or chord input never creates one.
- `pending_lease()` returns a nonzero lease only during the requested phase.
- `can_begin(lease, capability, same_battle, original_admission)` is read-only.
  `begin(lease, capability, {same_battle, original_admission, host_accepted})`
  consumes the battle only when every proof and actual host acceptance succeeds.
  Host refusal leaves the same pending lease unconsumed and reusable at that
  already-proven admission boundary; ordinary decoder route expiry still cancels it.
- `commit_enter(lease, {occurrence, sp, ra, verified})` requires an active exact
  lease, nonzero occurrence, and nonzero aligned SP/RA. It does not release output.
- `normal_tail(lease, {occurrence, sp, ra, return_value, restored_registers,
  normal_return})` requires the exact entered occurrence/SP/RA, verified restored
  state, and original return `0x6001`. It releases policy suppression immediately.
  The caller must immediately release the same host lease on that boundary.
- `cancel(context)` releases policy suppression and pending ownership but preserves
  consumption. It never claims normal completion. It does not itself call a host.
- `snapshot()` exposes phase/context/lease/generation/armed/consumed for inspection;
  `suppress_outputs()` is true only in active and committing phases.

Wrong-context and wrong-lease operations do not mutate a different owner's scope.
A malformed proof for the owned active/committing lease cancels that policy scope,
retains the consumed battle lock, and returns failure so the caller can release
host output. Duplicate owned commit entries and tails without entry also cancel.

## Explicit conservative recovery choices

The missing historical implementation cannot establish these edge-case details.
This version deliberately adopts the following stricter behavior rather than
claiming an undocumented historical match:

1. A duplicate or stale packet generation discards the release arm, even when its
   payload is unchanged. Every later accepted edge must follow another valid fresh
   release. An invalid packet raises the generation floor and cannot be repaired
   and replayed under the same generation. This may decline a skip if the caller
   repeatedly submits the same release packet; it never creates a false press.
2. Release means **all buttons released**, not merely Square released within a chord.
3. Zero, backwards or same-epoch restore disables that coordinator instance.
4. `UINT64_MAX` is reserved as terminal exhaustion for epochs, battle/prompt IDs,
   packet generations, lease sequences and commit occurrences. Counters saturate;
   no wrapped token becomes valid. An exhausted instance cannot restart itself.
5. Coordinator cancellation cannot prove that a consumed battle's original tail
   occurred. The retained decoder independently maintains that lock until its
   verified tail/root lifecycle before authorizing a later battle.

These choices have host-only coverage. Real title timing, input usability, battle
result parity, end-to-end performance and rendering remain unvalidated here.
In particular, output suppression alone does not prove that animations complete
faster: all original guest work still executes.

## Reproducible host-only validation

Run `./run_host_tests.sh` from this directory or any working directory. The script
selects this header/source explicitly and creates a unique `.build-host-*`
directory **under this directory only**. It uses only synthetic CPU/RAM fixtures,
retained host tests, and upstream runtime type/DRC headers. It does not run either
legacy preparation script, read game assets, link/run a title, or mutate old sources.

The default upstream source root is the restored
`upstream/psxrecomp-53a057f548cd1f93f1b4d8300caaeded72f4160d` checkout. An alternate
host-header checkout may be selected with `SRW_RECOVERY_TEST_UPSTREAM`; the result
is evidence only for the actual inputs recorded, not an implied pin exemption.

Five modes are covered: `-O0`, `-O2`, `-O2 -DNDEBUG`, UBSan, and ASan+UBSan.
Leak detection is disabled for the retained sanitizer environment, so this is
**not** a leak-check pass. Each mode runs:

- New pure coordinator suite, including all 65,536 16-bit button words
- Unmodified retained title decoder suite using synthetic memory
- Unmodified retained title decoder plus actual bridge bound to a fake host
- Unmodified retained fake runtime/SDL host suite using the original pinned DRC

The retained C debug-input nonconsumption test and exact audit-output assertions
also run. Audit-test files and logs are copied into the isolated output directory
so the retained assertion source remains byte-for-byte unchanged.

See `validation.json` and `host-tests.log` for this recovery run's evidence and
source hashes. Historical validation files are retained as historical evidence,
not rewritten or used to claim that this newly authored source ran previously.
