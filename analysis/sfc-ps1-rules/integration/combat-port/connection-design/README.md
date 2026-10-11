# Bounded damage-core connection: design only

2026-10-11. This directory preserves the unadopted arithmetic design. Later isolated CPU evidence is recorded separately in the parent report. **This design-stage work did not apply a game patch, create a derived executable, or run an emulator/natural battle.** Original EXE/ROM, existing battle captures, snapshots and user saves were not changed. No new tools were installed. The only executed work here was Python code generation into memory, read-only source inspection, static checks and independent arithmetic-model comparisons.

## Finding

A small self-authored MIPS-I damage-core candidate fits an existing arithmetic span inside PS1 routine `8007B598`:

- Replace `[8007B994, 8007BACC)`: exactly **312 bytes**; EXE offsets `[6C194, 6C2CC)`.
- Candidate: **208 active bytes**, 104 zero/NOP padding; resume at original `8007BACC`.
- No new RAM, code cave, stack allocation, memory stores or subroutine calls. Existing routine frame remains 1032 bytes.
- Keep the original builders, routine tail, normal result assembly, animation/display and HP commit code.
- This is a same-footprint candidate, **not proof of a globally minimal or hardware-safe implementation**.

**Shared-consumer caveat:** the routine also supplies damage predictions to forecast/counter/AI callers. A permanent splice changes those predicted values too, even though their code, map and deployment data remain unchanged. There is no per-caller guard or preserved native fallback in this design. It must not be described as modifying only final result production.

## Arithmetic and the missing parameter port

Let `W` be weapon power, `Tw` weapon factor, `P` selected pilot attack byte, `Ma/Md` morale, `Ta/Td` adaptation factors, `A` effective armor, and `Tmap` map factor:

1. `weapon_component = floor(W * Tw / 100)`
2. `attack_product = (10*P + weapon_component) * Ma * Ta`
3. `defense_product = A * Md * Td`
4. `core = floor(floor(max(0, attack_product-defense_product) / 10000) * Tmap / 100)`

This matches the **damage component** of the known SFC prepared-input core when `P` is the SFC attack byte, `A` is the already composed SFC defense value, and all supplied factors are SFC factors. It does not implement SFC hit calculation.

With the unchanged PS1 builders, those conditions are not met. It instead computes SFC-shaped arithmetic using PS1-native values: PS1's selected attack stat becomes `10*P`; PS1 armor is used directly for `A`; PS1 terrain tables and morale remain. SFC defense preparation is `armor_raw*10 + min(piloting,limit) + min(reaction,limit)`, which is not supplied by the native PS1 armor field. SFC joint terrain lookup and weapon terrain ranks also differ. No identities, base parameters, growth, upgrades, HP or EN have been ported by this splice.

The documented synthetic native vector changes core 298 to 1276. That illustrates the mismatch; it is not the measured GM/enemy battle. Native-input replays may become lethal, so they cannot be assumed to retain the previously observed nonlethal result/display/commit path. A paired, identified SFC/PS1 Amuro/Gundam/beam-rifle prepared-input fixture is preferable for any later controlled comparison, after its mapping and inputs are separately verified. A fixture is not evidence of natural battle behavior or a completed parameter port.

## Exact entry/exit contract

Entry is reached by fall-through after original `8007B990` creates `s3`. All addresses below are relative to that routine's current frame:

| Input | Location | Original consumer/preparation |
|---|---|---|
| Weapon power `W` | `u16(s3+30)` | `8007B994`; `s3=sp+10+20*(weapon_slot&FF)` |
| Weapon factor `Tw` | `s0`, one of 0/40/70/100 | decoding finishes `8007B8EC–B930` |
| Attack selector | `(u16(s3+32)>>8)&1` | `8007B9B0–B9C4` |
| Attack byte `P` | `u8(sp+37E+selector)` | `8007B9CC` |
| Attack morale `Ma` | `u8(sp+379)` | `8007B9E8` |
| Attack adaptation `Ta` | `u8(sp+3D0)` | original helper output saved at `8007B958` |
| Defense value slot `A` | `u16(sp+1DE)` | native effective armor, original `8007BA00` |
| Defense morale `Md` | `u8(sp+3A9)` | `8007BA08` |
| Defense adaptation `Td` | `u8(sp+3D1)` | original helper output saved at `8007B97C` |
| Map factor `Tmap` | `s7`, byte or default 100 | `8007B784/B790` |

At resume `8007BACC`, `s1=core` and `s2=51EB851F`, the original tail's signed `/100` reciprocal. Preserved: `s0`, `s3–s7`, `fp`, `sp`, `ra`, `gp` and every other unlisted GPR. Clobbered: `v0`, `v1`, `a0`, `t0`, `t1`, `s1`, `s2`, HI and LO. The tail reloads `t0`, retains the original half flag at `sp+3D8`, and uses the original saved-register epilogue/return in `8007BBD8–BC08`. No original saved stack slots are changed by the replacement.

The tail retains native argument-bit half damage, native special/absorption-zero paths and its usual 10..65000 clamp. The outer result builder still applies PS1 spirits, critical, defensive/special modifiers and final HP/kill rules. **The core output is not the final damage.** A SFC core result of 0 may still become native minimum damage 10 on an ordinary tail path.

## Delay slots, widths and capacity gates

`design_core.py` is an inert encoder; its CLI never writes a game image. `generate()` returns only self-authored bytes in memory. `test_design.py` independently decodes every word using the existing repository decoder.

- Every load has a non-consuming intervening instruction before use.
- Every HI/LO read has at least two executed instructions before another multiply/divide on both paths. Immediate reads after multiply/divide retain the original routine's interlocked-MIPS idiom; actual latency/hardware behavior is not tested here.
- The negative-product branch always executes `subu s1,s1,v1` in its delay slot. On underflow the branch reaches `zero_damage` and discards the wrapped value. Equality follows normal division and gives 0.
- The branch to `finish` and final jump to `8007BACC` have NOP delay slots. No control transfer sits in a delay slot.
- Worst native representation bounds: `W,A<=65535`, `P,Ma,Md,Tmap<=255`, `Tw<=100`, `Ta,Td<=120`. Attack product <=2,083,401,000; defense product <=2,005,371,000; map multiplication <=53,126,700. All fit signed32; the implementation uses unsigned products/divisions and explicit unsigned comparison. Denominators are constants 100/10000, never zero.
- These width bounds rely on the unchanged factor builders; corrupted or differently patched inputs are excluded.
- Full aligned EXE scan found no direct jump/call/branch encoding from outside into the replacement span. This is not proof against indirect entry or runtime overlays.
- More native division instructions replace reciprocal multiplies; cycle/timing equivalence, interrupt behavior and real PS1 performance are untested.

Exact original EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`.

Original replacement-span SHA-256: `70416c640f886f119b795ee8c88b0e7297d4c200eb348929c5808ba05518bb5f`.

Self-authored padded-code SHA-256: `37b1eed12f7b0a7a138acb3cd7c5047c4c7052e60b92e6c578da7242e7cbd1df`.

## Existing result/display/commit contract remains the owner

The unchanged normal path calls damage at `8009527C`, reads return `v0` at `80095284`, then eventually stores the same final `s2` into result `+4` and `+2` at `80095758/5C`. Side result records are `8013C110` and `8013C108`.

The prior natural battle observed `+4` transferring to display queue `80157428`, descriptor HP reducing during presentation, and **later** `+2` being committed once to raw HP by `80095A64`. This design adds no HP write; PS1 stays the sole commit owner. `+4=0` means the display transfer was consumed, not that raw HP has already been applied. The paired result fields must never be replaced by a pre-reduced raw HP value.

Unmodified originals previously demonstrated that path for one nonlethal exchange only. The new arithmetic has not traversed it. No claim is made about new flags, lethal/absorb/other branches, repeated application, all side effects, saves or full compatibility.

## Future application boundary, not authorization or an execution plan

For any separately approved test, code identity must be verified at the moment of use. Restoring an existing snapshot restores original RAM: patching only a copied boot EXE does not establish that the patched code is running. A disposable runtime would need a separately approved, verified post-restore code replacement and appropriate emulator code-cache handling. No snapshot serialization format, memory-write API or cache invalidation behavior has been assumed here. No such action was taken.

## Evidence and reproduction

- `static-evidence.json`: source identity, exact span hashes, direct-entry scan, capacity, register set and hazard checks.
- `test_design.py`: 7 passing tests, including 300 independent prepared-input model comparisons. These are Python/static tests, not 300 MIPS runs.
- `design_core.py --source /path/to/exact/boot.exe`: read-only inspection.
- Add `--listing` to display only the generated self-authored instruction listing.
- `python -m unittest -v test_design.py`: model/static checks, no emulator.

Source references, relative to `analysis/sfc-ps1-rules/`:

- `sfc/sfc_rules.py:combat_core`, `sfc/REPORT_ja.md` section 3, `sfc/core-runtime/REPORT_ja.md`: SFC prepared core `$009D1E–009E1A`, defense preparation and existing independent bsnes limits.
- `ps1/REPORT.md` sections 7–8 and `ps1/scripts/battle_arithmetic.py`: native arithmetic, tail and outer result modifiers.
- `ps1/result-boundary/REPORT.md` sections 1–3: `8009510C`, paired result fields, final HP and descriptor ownership.
- `ps1/counter-policy/REPORT.md` and `ps1/counter-action/REPORT.md`: shared prediction/counter consumers of `8007B598`.
- `ps1/battle-handoff/REPORT.md`: observed natural order, raw HP writer and scope limits. Its observer/captures are unchanged.

Stop state: the design is complete enough to review its ABI and size. Adopting it, mapping real SFC parameters, generating a fixture or applying a splice requires the next explicit project decision. No guard variants or execution were added.
