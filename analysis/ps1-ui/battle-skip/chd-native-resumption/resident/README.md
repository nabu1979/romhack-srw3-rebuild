# CHD-native skip core — selected 8MB build

## Current checkpoint

The selected implementation is a **linked native PS1 core for DuckStation with
Enable8MBRAM**, not the former unlinked D0 prototype. `build_core_8mb.py` produced
and fully read back a private **32768-byte** core at `80200000..80208000`:

`8f86991d69f8bc93c3a5969f079c81eb8c0619fb9f531b193b695503ea178720`

`CORE_BUILD_SUMMARY.json` records the selected build. Its original BOOT and metadata
inputs were unchanged. InitHeap and the original global VM dispatcher are unchanged.
The integration manifest contains eight hook sites / thirteen checked words
(including one unchanged delay-slot word). The separate media worker accepted the
core and manifest; this directory does not claim that the game has been run.

**No actual emulator/game execution was performed for this CHD core.** Original
game calls in the instruction models are stubs. The user will perform runtime
verification; full campaign compatibility and IRQ/active-owner failure recovery
are not established by these checks.

The separate loader must perform a restoring 8MB nonalias capability test **before**
reading the core into extended RAM, verify the payload, flush instruction cache,
and only then publish original-word-checked hooks. Without that gate the payload
must not be installed in an ordinary 2MiB environment. Loader/media status belongs
to the separate media checkpoint, not this emitter README.

## Selected source and execution contracts

| Source | Responsibility |
|---|---|
| `build_core_8mb.py` | Link disjoint code/state/private metadata; verify source preimages and complete output readback; emit private loader manifest |
| `input_pair_native.py` | Original player/enemy sample adapters; fresh mapped Square, authentic prompt/menu/caller and complete prefix; discard pending request at another prompt |
| `calculation_wrapper.py` | Original 89/sub04 handler once; record its canonical return and unchanged owner |
| `d0_admission.py` | Display admission before original D0/sub02; rejection preserves original branch behavior |
| `d0_gate_compact.py` | Consume the owned request once at the actual D0 branch, retaining original helper effects |
| `commit_wrapper.py` | Canonical 89/sub05 cooperative wait or one tail-call to the untouched original commit handler |
| `root_reset.py` | Drop an old request at authentic VM root initialization and replay the displaced instructions |
| `window_wrapper.py` | Preserve RA around the background-template repair callback, replay original two words, resume `80071534` |
| `source_contract.py` | Read-only verification of the approved BOOT and original hook/source contracts |
| `d0_gate.py` | Historical prototype, still imported for the pinned authored assembler and validation helpers |

The selected build also uses `../display/native_display.py`, its full 2560-byte
pool backup, and a separately verified private 782-byte metadata payload. Display
code, display state, owner state and metadata occupy disjoint regions. Game bytes,
BOOT, PSTs, metadata payload, core binary and resulting CHD are **not Git inputs**.
Only authored source and sanitized aggregates belong in the repository.

`dispatch_receipt.py`, `input_pair.py`, and `ingress.py` are **not installed by the
selected linker**. The original global VM dispatch remains intact. No old
54-callee drain, MAP_EFF-tail loader, or rejected `801606B0` heap carve is used.

### Input, cancellation and original control flow

Stationary/moved player callers are exactly `80011375` / `8001128D`; the enemy
profile has depth 6 with `800173B1` as the last return. The complete captured
prefix is checked, not merely the last word. The 32-byte owner state contains
phase, depth and six prefix words; it does not invent a host generation counter.

Original `80054998..80054BEC` builds raw and mapped input banks separately;
`54A40..54A74` applies the existing mapping. Player/enemy handlers consume mapped
F4/F2. The native adapter honors those same logical buttons without modifying the
mapping or requiring host-only raw==mapped / identity-table assertions. Release
must be observed in the prompt before the first Square-only press is consumed.

Player 52/00 local Circle returns 5003 into the original confirmation path. Enemy
51/01 returns 5002 into the original choice command. Enemy choice 5005/5007 are
**not** assumed to abort a battle: their FD/FC branches at `11D98` / `11DA4` return
to `11D80`, then `11D45` and another real prompt sample. That sample drops the old
pending request before arming anew. Only choice 5001 directly exits toward
`11DFB`. Therefore cancellation/reselection followed by ordinary Circle does not
inherit an older Square request. The real calculation and script advancement
remain original game operations.

### Waiting, commit and failure boundaries

Original VM handler return zero follows the epilogue without advancing the
operand. The canonical commit wrapper uses this real cooperative wait; it checks
operand `80011EEF`, depth `base+1`, the complete prefix and return slot `80011E8A`.

* Step 1: restored display completion; clear the request and tail-call original
  `800957A8` once.
* Step 2: verified **pre-lease** rejection; clear the request and continue original
  commit without candidate display. This is safe continuation, **not display success**.
* Step 0 or active-owner failure 3: wait; do not replay animation, fabricate a
  result, or restore an unknown owner's state.

Caller arguments, RA, SP and o32 callee-saved registers are preserved at the
function boundary. Ordinary caller-saved registers and HI/LO are not falsely
claimed to be preserved there. Root reset invalidates a request; it is not a
foreign display-lease rollback. Unexpected root replacement during an active
display remains a failure boundary, not a verified successful recovery path.

## Verification and reproduction inputs

Run from this directory with the existing Python environment:

```sh
python -B test_native_path.py
python -B source_contract.py /path/to/private/SLPS_025.30
```

`test_native_path.py` runs **28 focused checks** and imports `test_adapters.py`,
which runs **88 earlier adapter checks**. These cover emitted-instruction input
handling, cancellation→Circle, new release→Square, original call counts, rejection,
D0 ownership, commit handoff, held-Square suppression, and window-wrapper register
preservation. They are bounded authored instruction models, **not game execution**.
`NATIVE_PATH_RESULT.json` and `CORE_BUILD_SUMMARY.json` describe the selected scope.

Required dependencies outside this directory:

* `../display/native_display.py` and its authored validation sources.
* `analysis/ps1-ui/episode-title/index-cache-native/native_cache.py`, the existing
  authored assembler, SHA256
  `4fecb919ca95a50b64ea9d781ea1d181c01c9f1971dd88a6716d088b73bd2e96`.
* Separately held approved private BOOT and exact metadata inputs. The repository
  alone is intentionally insufficient to recreate game-derived files.

Emitter safety gates use explicit `ValueError` checks. Python `-O` disables test
asserts and must not be represented as independent behavioral verification.

## Historical, unselected preparation

These records explain development history, not the current deployment state:

* `d0_gate.py`, `test_d0_gate.py`, `MODEL_RESULT.json`: initial unlinked D0-only
  prototype; 424 bytes of code plus 32-byte state and 68 model checks. Its symbolic
  addresses and missing issuer were appropriate **then**, not current limitations
  of the selected linked implementation.
* `input_issuer.py`: superseded separate player/enemy size exploration; no current
  production or test import depends on it.
* `input_pair.py`, `dispatch_receipt.py`, `ingress.py`, `test_adapters.py`,
  `ADAPTER_RESULT.json`: earlier shared-input/global-dispatch/guarded-ingress
  design and model coverage. Some source helpers subsequently received safety or
  ABI refinements; the intermediate aggregate is not the final core's hash receipt.
  The tests remain an import dependency of the selected focused test.
* The earlier 928-byte head / MAP_EFF-tail budget exploration did not establish a
  complete fit. The `801606B0` heap-carve proposal was rejected. Neither layout is
  selected; no obsolete budget should be read as the current 8MB allocation.

Recovered RAM used during the earliest inspection contained an unrelated historic
cache hook. Final hook preimages were separately verified against the approved
BOOT; the RAM snapshot was never described as an entirely pristine BOOT image.
