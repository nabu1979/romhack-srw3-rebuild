# Fixed GM native diagnostic

One disposable, separately named media copy for the frozen phase65 candidate.
This is a technical connection diagnostic, not a distributable patch or an
arbitrary-state implementation. The original EXE/disc/BIOS and existing saves
are not modified. No helper is placed in guest RAM or a separate code carrier.

## Inputs and source boundaries

- Frozen source: phase65 save/readback commit
  `ebcdc97f811ef838fafb62a40d167eef45091c20`.
- Function `[8007B598,8007BC0C)`, 1,652 bytes (1,644 active + 8 padding).
- Function SHA-256
  `8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1`.
- Candidate EXE SHA-256
  `d898f9eb960dcba5192920f44ecec85c96966d0399a29d3f16cbbfd910738a34`.
- Candidate BIN SHA-256
  `7782f7ae5ca257ff119b72b2e06e736ddf7d21604fa49423487deef81b23552b`.

The EXE differs by 1,211 bytes only inside that function. The media differs in
only LBAs230257/230258, including their required EDC/ECC. All 246,255 sectors were
compared and independent checksum encoders agreed. The candidate boots normally
from unchanged SYSTEM.CNF into the existing EXE. An original emulator snapshot
is never treated as candidate execution; later slices restore only the preceding
candidate-run snapshot. New cards are copied forward between those slices.

## Observer guarantee

`native_observer.lua` reads and requests stop. It never writes CPU registers,
emulated memory, results, HP or resources and never calls a guest function.

- Original/candidate code identity and mapped internal boundary PCs.
- Fixed actor/slot/result/profile and 38 bounded source-table ranges.
- Saved caller/result pointer, raw/prepared morale, supported source-derived
  coefficients and the actual arithmetic result.
- Original tail contract, actual caller ABI, every existing outer stage and
  observed neutral barrier/shield/evasion returns.
- Pre-result store, both original result halfword stores, and pre-commit.
- Original resource observer plus strict pre-store actor/address/value/count
  gates and read-only display handoff points.

Unknown or unsupported state requests `PCSX.pauseEmulator()` before `PCSX.quit()`.
Quit alone is deferred by Redux and is insufficient for this fail-stop contract.
See the official [breakpoint API](https://pcsx-redux.consoledev.net/Lua/breakpoints/)
and [basic API](https://pcsx-redux.consoledev.net/Lua/redux-basics/).

Four known prediction callers remain on the unchanged 312-byte fallback path,
including after the single actual commit while returning to the map. The third
actual call is outside scope. Two tail zero helpers are required to be neutral
for actual only; fallback values are recorded without being substituted.

The three neutral special-helper calls are a conservative acceptance condition
from the previously bounded post-core source and current flags/actions. They
were not observed as a call-count fact in the old natural trace. If omitted or
non-neutral in this trial, the observer rejects rather than inventing success.

## Tests and execution

- Media selftests: 23 cases, normal and Python `-O`; no CPU execution.
- Runner tests: 9 (7 as executed; 2 later host-only manifest portability checks), normal and `-O`.
- Fixed resource observer table mocks: 5 scenarios / 213 checks.
- Native observer table mocks: 39 scenarios /3,470 checks, including host-state
  continuation across a pending callee or helper and contract-export identity.

For native Lua mocks, `test_native_observer.lua` directly requires
`PS1_NATIVE_DRAFT` to name this directory. The provided `run_lua_test.py` sets it
automatically to its own directory unless already configured, and sets
`PHASE66_SOURCE` for the resource mocks. It uses the already installed Lua 5.4
library; no packages or emulator are installed or started by these tests.

The actual run uses the existing authorized Redux 396 interpreter/OpenBIOS,
49 original controller slices totaling 36,900 frames. PS1 selection, hit/critical
and RNG, display, HP, EN and ammo writers remain original owners. Damage 325/357
are comparison oracles; the guest candidate must compute with live morale and
source-derived 49400/16830 and 52200/16435 coefficients.

`run_diagnostic.py` defaults to read-only preparation. `--execute` requires the
confirmed phase65 readback commit and a fresh private output directory. It never
changes controller timing or seeds to obtain a successful outcome. A proven
self-authored observer defect may be repaired with the same input and candidate, retaining failed evidence.

Raw RAM, screenshots, original bytes, generated media, and full runtime logs are
private. Only self-authored code and selected aggregate evidence are suitable
for repository storage. Media and guest bytes are not included in this source.

## Outcome

The single fixed diagnostic completed: 49 slices / 36,900 frames, 224 controller
actions identical to the recorded route, no observer rejection, no game retry.

- The native candidate calculated enemy325 / GM357 from source-derived fixed
  capability coefficients and live morale. Original result+4/+2 stores agreed.
- Display HP was observed through21 paired writes per side: GM900→575 and
  enemy800→443. Existing images visibly showed those HP values and EN91/80.
- The original single commit wrote raw HP900→575 and800→443 once each. Final
  values were read from fixed unit7/62 rows, not later-reused actor globals.
- EN remained91/80: two unchanged descriptor-writer stores per actor and no
  helper-EN store. GM ammo8→7 occurred once through the original ammo writer.
- The final map was visually verified and its pixel hash matched the original
  route endpoint. Original inputs, generated media and runtime observer source
  were unchanged.

Native caller-return counts:8008D5A8 prediction47,80095284 actual2. The other
three known callers8007C69C,80093F0C,80094034 each had0 native calls in this route.
The phase65 five-caller/287-case host checks are separate evidence, not five
native callers observed here. The actual calls took the SFC path; all47 observed
prediction calls retained original fallback.

This proves the limited chain: SFC-derived fixed capability coefficients × live
morale → native damage calculation → existing display and HP commitment for
this exchange. EN0 and one-ammo consumption agree only under this fixed input.
It is not a complete SFC battle-system port; selection, hit/critical/RNG and
special/resource ownership remain original PS1 behavior.

`aggregate-final.json` is the authoritative final aggregate. Recreating it with
normal Python and `-O` gives identical bytes. The six summary tests cover paired
writes, unchanged shared-successor visits, missing pairs and illicit HP changes.
`visual-review.json` records the separate visual inspection anchored to pixel
hashes. `media-validation.json` is a scalar-only projection of the private media
manifest; it includes no media bytes or local source locations.

## Aggregation and portability corrections

The first aggregate treated every visit to the shared display successor as an
after-store event. The corrected analysis pairs only42 actually observed stores
with their successor reads;643 additional shared-successor visits are retained
and verified not to change either tracked descriptor HP. No gameplay or runtime
observer change was needed. The failed draft remains private for audit.

After execution, the runner's metadata-only preflight was made portable:
it verifies canonical media-manifest gates rather than hashing path/inode/time
metadata. Media byte hashes and every substantive validation gate remain fixed.
`run_diagnostic_as_run.py` and `observer-source-freeze.json` preserve exactly
what ran. The current wrapper passed9 host tests and a read-only dry run; no
additional guest execution was performed. Guest candidate and Lua observers
were unchanged by this portability fix.

## Read-only aggregate reproduction

From this directory, with the existing private run and controller plan:

```sh
python -B summarize_diagnostic.py /authorized/run-01 \
  --plan /authorized/resource-replay-plan.json \
  --visual-review visual-review.json --output /fresh/aggregate.json
```

The output path must be fresh. This command only reads saved observations and
creates an aggregate; it does not start the emulator. `-O` performs the same
checks. Original media, snapshots, RAM, runtime logs and images remain private.

## Private reproduction layout

The runner requires the authorized input layout named in its `--private-root`: `inputs/ps1-original.exe`, `.bin` and `.cue`, the pinned Redux396 bundle, `resource-natural-battle/battle24-start-one-battle/initial.ram`, `resource-replay-plan.json`, and `resource-private-instruction-gates.json`. The latter two are existing private observation inputs; their raw instruction gates are not distributed here. Stage the pinned source from `../gm-diagnostic-gate/` as `phase65-gm-static-gate/` below that private root without modifying it. Supply the repository root separately with `--repo-root`. Public source alone does not contain the game, its snapshots, or the private replay inputs.
