# Bounded shared-consumer audit of the proposed damage splice

2026-10-11. Read-only inspection of the fixed PS1 EXE, SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`. The supplied project context is current main `d2da98e`; this audit uses its local analysis export and does not independently query GitHub. No game patch, derived EXE, emulator run, original-file change or GitHub write was made. Only this directory contains newly written source/results.

## Finding

Replacing `[8007B994,8007BACC)` inside `8007B598` affects **shared base-damage predictions and actual result production**. The replacement has no caller guard. Five direct J/JAL callsites exist in the exact EXE. Besides the known defend/evade and lethal-policy checks, a packed prediction producer feeds the existing counter weapon selector. Thus keeping PS1 maps, deployment and AI code byte-identical does not keep their decisions unchanged: the values they consume can change.

This is bounded static dataflow, not an observation that every caller executes in the paired case. The complete aligned EXE scan is conservative outside established code, excludes indirect transfer resolution, and cannot prove absence of RAM overlays or dynamically constructed callsites.

## 1. Direct callers and treatment of the returned value

### `8007C694`, in `8007C654`: defend/evade choice

- Inputs: `a0 = (attacker | 80) & FF`, `a1 = defender & FF`, `a2 = weaponSlot & FF`. The same flagged attacker is first passed to hit routine `8007B17C` at `8007C680`.
- The damage call's delay slot `8007C698` saves the **previous hit return** in `s0`. It does not save the damage return before the call completes. Damage `v0` is copied to `v1` at `8007C6AC` after return.
- Damage routine extracts first-argument bit `80` and halves its core in the preserved tail. This prediction is already half-damage plus the native tail's other handling.
- The chooser reads current HP `H = u16(*8013BD2C + 16)` and tests `D < H`. It selects FC (defend) only when that holds and `A >= 76`, or when `A >= 65` and `floor(100*D/H) < 71`; otherwise FD (evade).
- Its five known direct callers remain inside `80093C88`: `80093F48`, `80093FE8`, `80094098`, `80094138`, `80094154`. Existing block execution tested the decision block with injected A/D/H, **not a newly spliced damage callee**.

### `8008D5A0`, in `8008CC18`: per-weapon/target prediction records

- The enclosing producer is called by `8008CAD4` in `8008C710` when the current command byte `u8(*8013BF78+1)` is at least 2. Inside the producer, command byte 7 bypasses both hit and damage calculations at `8008D558`. Other eligibility and loop gates remain relevant.
- Inputs at the direct damage call are current unit `u8(8013C13C)`, candidate target `s2 & FF` and weapon slot `s5`. This callsite does not add the first-argument half flag.
- Define `bank = *8013BD78 + 0x404*weaponSlot`, `entry = u8(bank+400)`, and `record = bank+8*entry`. The producer stores target byte at `record+4`, hit return at `record+7`, and damage at `record+0` as `(oldWord & 1) | (D << 1)`. Bits above the preserved low flag are replaced. This is a full word store, not a 16-bit damage truncation.
- Existing counter weapon selector `8007C33C` reads the same bank, uses the same `0x404` stride and 8-byte records, loads the word at `8007C56C`, unpacks `D = word >> 1` in the delay slot at `8007C578`, and reads hit byte `+7`. It compares D with the current best damage at `8007C5A8` and updates the selected weapon/best hit/best damage at `8007C5D4..5DC` under its existing conditions.
- This proves one indirect **counter weapon ranking** consumer of the changed prediction. It does not establish the full weapon/target AI policy, all users of `8013BD78`, every command mode, or any observed change of weapon choice. A stale precomputed record would not change until the producer recomputes it; installing arithmetic alone does not rewrite existing prediction records.

### `80093F04` and `8009402C`, inside `80093C88`: counter-policy lethal predictions

- Each is reached only after a nonzero hit result. Inputs are attacker byte at `s1-1`, defender byte `8013BFFD`, and weapon byte `8013C0AC`; these callsites do not add the first-argument half flag.
- The return is compared unsigned with current effective HP `u16(*8013BD2C+16)` at `80093F20` / `80094048`. A nonzero hit, `D >= H`, and an existing special gate can route to defend/evade choice. Mode 2 additionally has its separate attacker/defender level condition. Existing weapon failure fallbacks are unchanged.
- Altering D can change routing before any actual result is made. This alone does not replace PS1 counter policy with SFC counter policy.

### `8009527C`, in `8009510C`: actual result builder

- Inputs are resolved side attacker, resolved defender, and `action[side]`. When an existing link condition is present, this caller ORs bit `80` into the **second** argument at `80095260`. That changes defender/reference selection inside the damage routine; it is not the first-argument prediction-half flag.
- Return `v0` becomes `s2` at `80095284`. Native spirits, critical, defensive/special effects, final minimum/HP limits and kill handling remain outside the splice. Actual ordinary defend is a later `srl s2,1` at `80095314`; it is distinct from prediction-half in the damage routine.
- The final builder stores equal `s2` halfwords to result `+4` and `+2` at `80095758/5C`. These are final result fields, not the arithmetic core. The existing display and raw-HP owner still consumes them later; the candidate introduces no HP store.

## 2. Forecast wording needs a precise boundary

The prior counter/forecast report identifies visible forecast routine `8009B248`. A scan of `[8009B248,8009B76C)` finds a direct call to **hit** routine `8007B17C` at `8009B6E4`, and no direct call to damage routine `8007B598`. Therefore this audit supports changed damage predictions used by counter logic and ranking, but **does not prove a visible numeric damage forecast** or that the displayed hit percentage is directly altered by the damage splice.

Indirect UI changes remain possible if changed predictions cause a different selected action or weapon. That is a consequence of the established dependencies, not an observed UI outcome. Hit arithmetic itself is not part of this candidate.

## 3. Shared ABI and tail contract

The original routine allocates 1032 bytes and rebuilds two effective robots and two effective pilots. The first argument is masked to a 7-bit attacker index while bit 7 is saved to `sp+3D8`; the second argument's bit 7 selects a separate reference path. The bounded prefix CFG, treating called helpers as returning normally, has one exit into the arithmetic span at `8007B994`. There is no per-caller bypass around the splice in that prefix.

The proposed self-authored code remains 208 active bytes plus 104 NOP bytes within the 312-byte span. It reads the prepared weapon/stat/factor fields described in the connection design and resumes with `s1=core` and `s2=51EB851F`. It does not allocate a new frame, store memory or call a helper. Original `s3–s7`, `fp`, `sp`, `ra`, `gp` and the saved-register slots are retained. The original epilogue restores callee-saved registers and returns the tail's `v0`; callers must not consume raw `s1` as the return.

The retained tail:

1. Applies first-argument prediction-half to `s1` before its subsequent handling.
2. Calls `800B3E88` twice and has a difference-based percent adjustment using `s2`. In this exact original EXE the callee is `jr ra` with `v0=0` in its delay slot, so the difference adjustment is inactive. Keeping the reciprocal is still the stated tail contract; a runtime replacement of the helper has not been excluded by static EXE inspection.
3. Preserves special capacity/absorption-related limiting and a separate zero-return path; their full gameplay meaning is outside this audit.
4. On its ordinary path clamps to 10..65000. Consequently core 0 may return 10, including after prediction-half, rather than returning an SFC core zero.
5. Restores original saved registers and returns through `8007BC04`.

No new ABI contradiction was found in these consumers. Static load-delay and HI/LO spacing checks pass in the existing candidate; they are not instruction execution, latency, interrupt or real-hardware proof. A permanent splice changes every invocation that reaches this span with its then-current builder outputs.

## 4. Exactly what the paired Amuro/Gundam/beam-rifle L8 fixture establishes

The paired file identifies SFC pilot/unit/weapon `3/39/56` and PS1 candidates `181/1/2` by the prior name evidence. It is a synthetic symmetric prepared-input fixture, not the previously observed GM/Hayato exchange and not proof of a naturally deployed mirror battle.

For this one fixture, supplying **all** the stated SFC prepared values at the splice boundary gives the arithmetic-model core 650: `W=550`, selected pilot byte `P=34`, composed defense `A=240`, both morales and all relevant factors 100. Passing the already-scaled attack 340 into the candidate's attack byte slot would be wrong; it expects 34 and applies the scale itself. Using native PS1 armor 120 instead of composed SFC defense 240 also violates the fixture.

Only under the ordinary preserved tail, unchanged zero stub and absence of the special branches:

- First-argument half flag clear: base routine return would be 650.
- First-argument half flag set: base routine return would be 325.
- A recomputed ordinary unhalved packed prediction would encode 1300 or 1301 according to the retained low flag, and the selector would decode 650.

These are conditional Python/static implications, **not a guess of final damage**, actual caller outputs, or a completed parameter port. No fixture current HP or native hit result is established, so this audit does not choose FC/FD, a lethal-policy branch or a weapon. SFC hit core 57 is a separate known fixture output and is not supplied by this damage-only splice to any hit consumer. The fixture's maximum HP 1500 must not silently become current HP.

The unchanged PS1 builders do not naturally supply the whole fixture: raw SFC pilot attack, composed SFC defense and SFC terrain factors still require a separately designed parameter path. Injecting prepared values only on an actual-result invocation would not establish matching prediction inputs in the other consumers. Conversely, changing the shared arithmetic does not migrate those inputs by itself.

## 5. Static evidence versus prior observed execution

New work here: five direct-call matches, 67 instruction anchors, 11 range hashes, prefix control-flow convergence and Python fixture/packing checks. No game code was executed.

Prior evidence being reused:

- Counter choice runtime tested original `8007C69C..8007C72C` with injected values; damage `8007B598` was not run as part of that block test.
- Counter policy runtime tested relocated short branch slices after the damage call; it did not run the full policy, builders, damage callee or weapon selector.
- The original natural GM/Hayato exchange observed downstream result stores 336/326, display handoff, and each raw-HP commit once. Its observer lists no breakpoint at the five damage callsites, the damage entry, or the proposed span. This supports the existing result/display/commit contract in that one original exchange, not newly patched execution or the paired Amuro/Gundam fixture.

Neither the paired 650 arithmetic nor static reachability proves a naturally reached new result, a final damage number, observed AI behavior, lethal/special compatibility, exactly-once correctness in every battle, or full SFC combat equivalence.

## 6. Reproduction and stop point

From this published directory, using the exact owned EXE:

```sh
python -B audit_consumers.py /path/to/owned/boot.exe --analysis-root ../../.. \
  --pair ../dependencies/paired-input.json --design ../connection-design/design_core.py \
  --output /path/to/new-evidence.json
SRW3_PS1_EXE=/path/to/owned/boot.exe python -B -m unittest test_consumers -v
```

Ten static/model/output-safety unit tests pass in normal and optimized Python (the original audit had eight; publication added two rejection tests). Without an owned EXE, saved numerical evidence is checked and the original opcode test is skipped. Original source SHA-256 is unchanged. The audit is complete at this shared-consumer boundary. No caller guard, patch, additional scenario, exhaustive AI search or emulator test has been added.

Primary local references: `connection-design/README.md` and `design_core.py`; `dependencies/paired-input.json`; analysis `ps1/REPORT.md` sections 7–8; `ps1/counter-action/REPORT.md`; `ps1/counter-policy/REPORT.md`; `ps1/result-boundary/REPORT.md`; `ps1/battle-handoff/REPORT.md` and `observe_battle.lua`. The additional packed-record connection is verified directly by this audit's source-bound anchors and range hashes.
