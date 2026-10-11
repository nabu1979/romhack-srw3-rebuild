# Isolated PS1 damage-core CPU prototype

2026-10-11. Completed bounded validation, not an adopted game patch.

## Result

The self-authored 208-byte MIPS-I arithmetic candidate, padded to its existing 312-byte span at `8007B994..8007BACC`, executed in the already-installed PCSX-Redux interpreter with OpenBIOS. The fixed owned source EXE was opened read-only. Only the candidate, a self-authored bootstrap, and **572 bytes of identified original-code slices** were placed in a disposable private fixture. Retail startup, the original prepared-input builders, natural battle, existing cards, and snapshots were not loaded. The emulator created fresh blank cards in each new private runtime directory; no user card was reused.

- **42 distinct CPU cases passed** for both the candidate core and retained original tail.
- **39 cases** also match the existing, independently authored SFC prepared-input model.
- **3 cases** exercise wider native representation bounds and match an independent integer reference; they are outside the SFC model's accepted domain.
- **85 runtime code-identity checks** compare every candidate/original-slice byte in loaded RAM against the verified fixture: before and after each core plus completion.
- Every core invocation left its entire **1032-byte frame unchanged** and preserved all GPRs outside the declared clobber set. Static encoding also confirms the candidate has no memory-store instruction.
- **24 downstream numeric/guard fields passed** for one computed-damage-to-result/display/HP flow.
- **12 host tests passed normally and 12 with Python optimization enabled**. Invalid inputs, wrong source hashes, direct/symbolic/hard-link output aliases, pre-existing output directories, altered fixture bytes, and altered observations are rejected with explicit exceptions. The host tests do not run an emulator.
- A final same-case optimized reproduction produced byte-identical EXE, manifest, observer configuration, and observed JSON. Repeated runs are not additional distinct cases.

Representative measurements:

| Prepared case | Core at `8007BACC` | Retained PS1 tail return |
|---|---:|---:|
| Paired Amuro/Gundam/beam-rifle L8, synthetic mirror input | 650 | 650 |
| Same input, alternate attack selector | 650 | 650 |
| Zero attack / equal products / defense greater than attack | 0 | 10 |
| Native half flag on core 650 | 650 | 325 |
| Native half flag on odd core 651 | 651 | 325 |
| Core below native minimum | 9 | 10 |
| Maximum stated SFC attack domain, no defense | 10200 | 10200 |
| Wider native representation maximum attack | 531267 | 65000 |

The retained tail is byte-identical over `8007BACC..8007BC0C`, including its epilogue. Its two calls reach the original eight-byte zero-return helper at `800B3E88`. Fixture inputs select the ordinary neutral special path. The test covers native half/minimum/maximum behavior, not all absorption or special branches. **Core zero becoming native damage ten is an intentional retained-PS1 difference, not proof of SFC final-damage equivalence.**

## One downstream ownership check

The first candidate invocation actually calculates 650. That returned value is saved and subsequently loaded into the result-store slice; the routing code does not inject a literal 650 damage value.

1. Original paired stores write `result+2=650` and `result+4=650`.
2. A **self-authored ordinary routing adapter** reads `+4`, writes the presentation queue, and clears `+4`. This is not execution of the natural game's enqueue chain.
3. Original presentation steps reduce descriptor HP `1500→1338→850`, while raw HP stays **1500**. The independent drain model takes 23 effective steps. Runtime checks observe the first step, a fixed 41-call drain schedule, and later checkpoints, not a trace of every step; additional scheduled steps leave the state unchanged.
4. Only after presentation completes, the original result reader and ordinary raw-HP slice commit `1500→850` **once**. Result `+2` remains 650 and `+4` remains zero.
5. Four further display steps leave descriptor/raw HP at 850 and queue zero. Adjacent guards remain unchanged.

This establishes a bounded compatible value/ownership route for a positive nonlethal result. It does not prove automatic natural-game integration or that the ordinary commit function is idempotent. The harness explicitly calls the commit once; a second commit is not tested or implied safe.

## Exact boundaries and safety

- The candidate's existing source and generated padded-code identity are unchanged. GPR clobbers: `v0,v1,a0,t0,t1,s1,s2`; HI/LO are also clobbered. At resume, `s1=core`, `s2=51EB851F`.
- Original slices retain their addresses and bytes. Four short slices have self-authored `jr ra; nop` returns placed **outside** their copied ranges.
- All decoded direct edges remain within declared copied slices or their explicit return boundaries. The result-reader's action branch is not taken with the supplied action zero; indirect returns use controlled harness return addresses.
- No full original executable payload, map, deployment, or asset is included in the fixture. Only declared code ranges plus bootstrap are nonzero.
- No new software install, original image patch, existing snapshot/card input, natural game run, or permanent runtime splice occurred. These source and numeric results are published as research; game/BIOS/fixture payloads are excluded.
- `private/` contains derived executable material and runtime internals; **do not publish it**. Publishable artifacts are the self-authored sources and hash/numeric reports listed below.

## What remains unproved

- The live SFC-to-PS1 parameter adapter: identity, level, growth, upgrades, weapon selection, terrain meanings and status inputs. The paired fixture injects prepared coefficients; it does not alter map/deployment data.
- Hit **57** is still an existing SFC model result only. This prototype does not implement hit arithmetic, RNG, hit/miss, or draw/save ownership.
- Critical, spirit, defensive, absorption, lethal/kill and other post-core rules; resource consumption and flags.
- Shared damage-prediction/counter/AI effects; visible numeric damage-forecast UI remains unproven. The candidate's eventual arithmetic span belongs to a shared routine; no caller-specific guard or native fallback is established.
- Real PS1 timing, interrupts, hardware behavior, dynarec/cache handling and whole-game compatibility. Reported interpreter cycles are diagnostic only; they are not measured real-console timing.
- Names of original SFC UI fields. Numeric prepared-input consumer roles remain valid, but earlier labels such as the `+0D` pilot field are not newly verified UI labels.
- Money, upgrade-cost policy and two-action policy are unchanged and undecided by this test.

## Reproduction and artifacts

The published scripts discover rule sources relative to the repository and take explicit owned input paths. A fresh build/run after this portability change matched the original fixture and observed JSON byte-for-byte; its manifest records the actual published design-source hash. Source identity was not rewritten into an old manifest.

```sh
python -B build_probe.py /path/to/exact/boot.exe ../dependencies/paired-input.json private/new-run
python -B run_probe.py --workdir private/new-run --redux-root /path/to/already-installed/redux/squashfs-root
python -B verify_probe.py /path/to/exact/boot.exe ../dependencies/paired-input.json private/new-run results-new
SRW3_PS1_EXE=/path/to/exact/boot.exe SRW3_PORT_RUN=private/new-run python -B -m unittest -v test_probe
SRW3_PS1_EXE=/path/to/exact/boot.exe SRW3_PORT_RUN=private/new-run python -B -O -m unittest -v test_probe
```

The initial final measurement was private `run03`; `run04` was its exact optimized reproduction. Publication uses a new same-case portable-layout run, with equal fixture/observer configuration/observations. Earlier `run01` stopped on the entry observer because Redux exposes register names `r0/s8`, not `zero/fp`. The actual first exception was “has no member named 'zero'”, before candidate execution. The observer was corrected; `run02` completed all 42 cases before runtime byte-identity checks were added. These are development/reproduction histories, not additional coverage.

Publishable files:

- `build_probe.py`, `observe_probe.lua`, `run_probe.py`, `verify_probe.py`, `test_probe.py`
- `results/runtime-results.json`: all 42 prepared inputs, expected/observed core/tail values, invariants, downstream numbers and limits
- `results/slice-evidence.json`: original slice addresses, lengths and SHA-256 identities, without original code bytes
- `results/reproduction-validation.json`: exact reproduction, test counts and run history
- `results/tests.txt`, `results/tests-optimized.txt`
- `SHA256SUMS`

Source EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`.

Candidate padded-code SHA-256: `37b1eed12f7b0a7a138acb3cd7c5047c4c7052e60b92e6c578da7242e7cbd1df`.

Private fixture SHA-256: `b68a0581bcfa543c148ca3e5c2899a95e35a0b2bc4ad06e7b2aa02b3fab11a6d`.

Stop state: bounded CPU oracle and one synthetic consumption route completed. No natural integration or permanent adoption is implied.
