# Semantic core recovery v1: bounded host-only reconstruction

New private-authored code, 2026-10-19. No new license grant. This is not the
missing historical `tape.py` or `script_owner` implementation and does not claim
their hashes, ABI, or complete behavior. Historical source notices in retained
evidence remain unchanged. No runtime, emulator, original generated shard,
private game image, or GitHub repository was modified by this package.

## What is implemented

`script_owner.hpp/.cpp` reconstruct the source API visible in the saved runtime
adapter: Owner, Memory, ReadSpan/WriteSpan, InstallRequest, PhaseProof, and the
referenced state/outcome/disposition names. Aggregate assignments from the saved
adapter with differently sized std::array images compile in the tests. This is
call-shape compatibility, not a claim that the entire old adapter was linked or
its historical owner implementation recovered.

The owner is deliberately restricted to canonical 2 MiB RAM and two known
whole-capacity spans, 0x801606DA/280 and 0x801636DA/322. It allocates no memory,
executes no guest code, and never restores automatically from a destructor.

- Authenticate both complete current spans against independently authenticated
  original images before the first write callback. All eight installation
  proof obligations must be supplied explicitly by the integration.
- Before any potentially partial store, mark ownership installed. A false write
  callback is considered possibly partial even if it happened to write zero.
- Any write/readback/reentry/foreign-byte failure after that transition returns
  stop_dispatch. It never requests rollback or original-entry replay.
- Restore both exact backups only at the separately proven retirement/unwind
  boundary, with all seven phase proofs and exact owned replacement equality.
  Check both originals again after restoration before marking completed.
- Bind memory callback identity/context throughout ownership. Copy request
  bytes, token and callback values before invoking callbacks.
- Genuine monotonic timeline change discards host backup/binding without any
  Memory argument or callback. Timeline regression/zero/reentry fail-stops.
- Completed owners stay single-use unless the explicit new lifecycle below is
  used. Stale retired-battle install/phase/finish attempts after rearm fail-stop;
  they cannot obtain an original-entry fallback for the old occurrence.

## Caller obligations and integration limits

The proof flags do not inspect the CPU, task graph, leases, audio, or code
identity. Their field names are this reconstruction's explicit contract, not
recovered names from the absent header. A caller must prove each obligation
from current coherent state and authenticated sources. `true` from a synthetic
fixture or saved preconfirmation snapshot is not such evidence.

Read callbacks must be coherent, nonmutating, nonthrowing, bounded and serialized.
Write callbacks must preflight both spans before the first store, use only the
ordinary admitted RAM path, touch no other bytes, and perform no callbacks,
allocation, guest dispatch, cycle advancement or concurrent access. Callback
reentry is conservatively fatal; this class is not a thread-synchronization API.
Callers must act on stop_dispatch immediately, before further guest dispatch or
same-timeline output release. The class itself does not terminate a process.

The idempotent same-token install path returns continue_owned without rereading
bytes or refreshing proof flags. It is not a health check. Runtime health,
exact held-asset checks, stable configuration, and the real adapter's reentry
and end/cancel guards remain mandatory. This package replaces none of them.

The saved adapter is bound to a one-use old-SFC owner. Its certificate,
second-bank qualification, script layout constants and completed branch are not
made valid for original-PS1 results or multiple battles by this new owner.
Do not enable that adapter by changing a hash or setting its proof flags true.

## New explicit per-battle lifecycle

After phase() restores both spans, finish_battle() requires:

1. Original cleanup has finished.
2. Original result commit has finished exactly as the original owner requires.
3. The valid normal output-release boundary has been verified, before release.
4. No queued new producers remain under the relevant closure.
5. The host owner is still serialized, and both original spans still compare.

This last equality is a new conservative gate. If genuine cleanup overwrites or
releases these spans before normal output end, integration needs a separately
source-proven earlier witness and lifecycle design. Do not loosen equality or
claim that the current gate has been established in a running game.

Only after successful finish_battle() can rearm() accept an increasing, nonzero
battle serial on the same timeline. Its five explicit proofs require the prior
output lease to have ended, a qualified next prompt, a fresh Square request,
the original result owner, and serialized ownership. Rearm clears the host
backup, binds that exact next battle, and performs no memory callbacks. The
next installation must independently authenticate its original script image,
source contract and live conditions again. No automatic or timeout-based rearm
exists. The saved adapter never invokes either new API and remains single-use.

## Tape work: recovered fragments, missing complete program

`tape.py` has two deliberately separate capabilities:

- A byte-candidate helper authenticates both entire supplied sources and both
  source spans, then applies only a finite ordered, disjoint, nonempty,
  length-preserving list of exact-expected-byte edits. All unmentioned bytes and
  tails remain exact. It performs no file or guest writes. Source hashes must
  come from independent reviewed evidence, not be chosen to match an arbitrary
  input file. This helper alone supplies no semantic permission for an edit.
- A source-authenticated palette-fragment builder checks the actual whole asset
  hashes, main hashes and exact finite E0/E1/F8 task shape. It expands only final
  FF to F5/9F/FF, producing 32/46-byte fragments. Optional four-pass retiming
  changes only the two documented delay sites in each private copy. Every
  original E0 and all 32 E1 invocations remain ordered. Original source assets
  are never changed or emitted.

Both candidate types always report runtime_qualified=false, and the runtime
tape admission function always rejects. There is no runtime header emitter,
missing-old-hash override, substitute expected_asset_data.hpp, or complete
replacement-main generator. The known palette fragment does not recover:

- Exact complete main layout, main-end/used sizes and inline task placement.
- Publisher command operands/order, enqueue fixups and acknowledgment flow.
- Camera/text/helper return layout and the second-side return constant.
- Full original-PS1 task/audio/resource/voice/current-entry closure.

Those are necessary before a newly versioned complete tape can be generated,
reviewed and integrated. The old 193/234-byte used-size statements and the
synthetic fixture's XOR pattern do not specify those missing instructions.

The four-pass option also depends on the independently proven reachable intro
continuations, source4/F6 terminal state, complete task walks, ID8/signal31
exclusivity, no later signal0 writer, stable resources and original task/VM
ownership. Computing a fragment does not establish those live conditions.
No performance improvement is asserted.

## Evidence and tests

Evidence was fetched at nabu1979/romhack-srw3-rebuild commit
1b968743611d3c5b0fe396c9369f86e9a237e0dd. See evidence/*.json for exact source
URLs, retained content and Git blob IDs, and source-pins.json for local hashes.
Key evidence is the saved runtime/adapter fixture, integration and field
reviews, palette prepare/test sources, and palette-delay/intro-barrier reports.
The original palette source hashes are also corroborated by static reads of
the user's existing MODE2/2352 BIN. No game bytes are saved here.

Run `sh run_host_tests.sh` for synthetic owner and Python tests. The owner runs
with -Werror in debug, O2, O2/NDEBUG, UBSan and ASan+UBSan. Leak checking is
disabled; address and undefined-behavior checks remain enabled. See
host-tests.log and validation.json for current results.

Optional read-only original-source check:

    python3 validate_original_inputs.py /path/to/SRW3_UI_20261013.bin

It verifies the entire F_BEFF.BIN archive, exact relative table extents, both
original asset/main identities, finite palette call order and pass counts,
then emits aggregate JSON only. This host model is not CPU/device equivalence.
See source-validation.json for the current actual-input result.

The complete historical adapter suite was not linked: its missing audio/owner
dependencies are not substituted by new production stubs. The new owner tests
cover only this reconstruction and API idioms, with entirely synthetic bytes.
No runtime/game build, guest execution, listening test, live admission, or
multi-battle gameplay acceptance was performed.
