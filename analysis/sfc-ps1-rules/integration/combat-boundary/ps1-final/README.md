# PS1 final-damage boundary and isolated SFC candidate

2026-10-11. Bounded source/CPU validation, not a game patch.

## Results

- **94 distinct PS1 cases** execute the byte-identical native tail and actual post-core slice. Every numeric stage, result halfword and flag matches the independent model.
- **183 distinct SFC final-boundary inputs** execute a new **116-byte self-authored MIPS-I candidate**. Every damage/kill output matches the integer reference. All GPRs outside `v0,v1,t0,t1` are preserved on every invocation; static encoding contains no store or call.
- The MIPS candidate also matches damage and kill marker for **77 original-bsnes observations, representing 70 unique final-input projections**. Those observations come from the adjacent SFC package. RNG choices and status translation are supplied as resolved inputs, not reimplemented here.
- These are **277 distinct added fixture cases**. Intermediate runs and exact reproductions are not extra coverage.
- **95 runtime code-identity checks** cover copied native code, neutral adapters, candidate and return adapter. The bootstrap is checked at the first post-core entry and at completion. Native post-core preserves target HP and the adjacent result guard in every case.
- **25 host tests** pass normally and with Python optimization enabled. They include overflow/domain rejection, numeric observation tampering, wrong source, output aliases, dangling output symlinks, and incorrect SFC source/schema/span evidence.

The SFC final candidate receives a prepared `core` register value directly. It is **not connected to or continuously executed after the previous phase's 208-byte damage-core candidate**. The two CPU exercises establish separate arithmetic boundaries. No live parameter adapter or permanent splice exists.

## Native PS1 tail contract

Range `[8007BACC,8007BC0C)`, with original zero-return helper `[800B3E88,800B3E90)`.

1. Any nonzero `sp+3D8` byte causes arithmetic right shift by one. This byte originates from the first argument's prediction-half flag in the full routine. It is distinct from actual defend below.
2. Two calls to the original `800B3E88` return zero in this exact EXE, so the intervening percent-difference correction is zero.
3. If selected weapon `+32 bit9` and defender prepared flags `sp+364 bit20` are both set, limit damage to `maximum HP-current HP` when the signed comparison says current HP plus damage exceeds maximum HP. The relevant HP fields are `sp+1D6/+1DA`.
4. If selected weapon type byte `sp+4E+20*slot` is at least 2 and defender flags bit80 is set, return **zero**, bypassing the normal minimum.
5. Otherwise clamp to **10..65000**.

The model accepts nonnegative signed core values, but rejects signed overflow in step 3's current-HP sum. This matters only outside the tested prepared-core bounds. Prediction halving precedes that sum. A gap of 9, 0 or even a synthetic negative gap still becomes 10 on the ordinary clamp path; the explicit zero gate wins over it. These are source-instruction semantics, not new naming claims for absorption/type fields.

Examples: core0→10; core651 with prediction-half→325; core531267→65000; qualifying zero gate→0.

## Native actual post-core contract

Byte-identical range `[80095284,80095760)`. The full caller's call to shared damage at `8009527C` and its prepared-input builders are not executed here. Most cases feed a measured tail return into this slice; explicitly labelled `direct_*` cases inject an isolated boundary value such as 1..9.

Order and exact gates:

1. Read attacker `UNIT_WORK+8`. Bit27 (魂) gives ×3; otherwise bit17 (熱血) gives ×2. Both flags mean ×3.
2. Result bit2 gives **floor(damage×15/10)**. In the bounded domain the unsigned reciprocal multiplication is exact and does not overflow.
3. Actual defend is **floor(damage/2)** only when `(result_flags & 30)==20`. Mode30 is not defend. This is the separate instruction at `80095314`.
4. Native barrier/half/evasion helper callsites remain, but the fixture supplies three explicitly self-authored neutral return-zero adapters. Linked-target byte is FF, opposite action is not FB. The source branch that rebuilds a linked target and the barrier jump table are forbidden and were not reached.
5. Existing evade mode10 or special-result bits80/100 can zero damage and clear the hit bit; those gates were exercised independently of special-helper discovery.
6. Raise only **positive 1..9 to10** (`800955D0..DC`); zero stays zero.
7. Mercy bit22 acts only if attacker pilot `+12` is strictly greater than defender `+12`. If remaining HP would be below10, damage becomes `max(0,currentHP-10)`. There is no renewed minimum after mercy.
8. Ordinary damage is capped at current HP. Damage at least current HP sets result bit3, including synthetic HP0. Identical final halfwords are stored at result+2 and result+4.

There is **no second 65000 clamp after spirit/critical**: tail65000 ×熱血 with HP65535 produces final65535. A separately labelled nonordinary absorption-flag probe bypasses HP/kill limits and demonstrates u16 storage truncation; it is not part of the ordinary contract and is rejected by the default model unless explicitly opted in.

| Prepared core / flags | Native observed stages / final |
|---|---|
| 651, critical + defend | 651→976→488 |
| 651, 熱血 + critical + defend | 651→1302→1953→976 |
| 651, 魂 + critical + defend | 651→1953→2929→1464 |
| 65000, 熱血, HP65535 | 65000→130000→65535 |
| 651, qualifying mercy, HP9 | 651→0 |

The spirit/critical stacking statement is conditional on the supplied status/result bits. This fixture does not execute native critical RNG production.

## SFC candidate contract and ABI

Self-authored function at a disposable fixture address `80154000`, 116 bytes:

- `a0`: prepared core u16
- `a1`: current HP u16
- `a2`: explicit test flags: hit1, defend2, critical4, heat8
- `v0`: final damage
- `v1`: kill marker8000 or0; this is not a complete native result record

Miss returns zero without a new kill marker. Hit: defend half first; critical **or** heat causes one doubled branch capped at9999; zero becomes1; current HP cap and kill equality apply last. Without critical/heat there is no local9999 cap. Established prepared inputs are at most10200; larger u16 cases only test artificial instruction/carry boundaries.

Native PS1 and SFC therefore differ even with the same explicitly supplied numeric core. With core651, defend+critical gives native488 and SFC650. With heat+critical and no defend, native1953 and SFC1302. Core0 on an ordinary hit is native10 and SFC1. These comparisons do not assert identical natural battle state or identical parameter builders.

## Bounded skill60 source clarification

`skill60-source-evidence.json` audits only the three special helpers relevant to the existing live observation.

- `80098140` requires defender prepared `+198 bit27`, then scans four pilot `+1E` bytes for a first ID60..68. ID60 has coefficient1. A nonzero helper return causes the later half at `800954C8`.
- Builder `800B6B54..6B6C` derives that eligibility bit from robot record `+9 &10`.
- Barrier `80097CEC` does not directly scan pilot60; evasion `80098034` scans pilot69..77 instead.

Thus active pilot60 alone is insufficient to label a battle neutral. The adjacent live-adapter audit independently identifies its displayed name and the natural actors' eligibility. Our neutral adapters are not evidence that the actual skill cannot fire. No probability-distribution or Japanese label is established by this file alone.

## Reproduce

Only Python standard library and the already-approved Redux/OpenBIOS installation are needed. Paths are explicit; no private source/tool path is embedded in public scripts.

```sh
python -B build_fixture.py /path/to/exact/boot.exe /path/to/fresh-private-run
python -B run_fixture.py --workdir /path/to/fresh-private-run --redux-root /path/to/existing/redux/squashfs-root
python -B verify_fixture.py /path/to/exact/boot.exe /path/to/fresh-private-run /path/to/new-results.json --sfc-results ../sfc-final/final-runtime-results.json
python -B audit_skill60.py /path/to/exact/boot.exe /path/to/new-skill60-evidence.json
python -B -m unittest -v test_boundary.py
python -B -O -m unittest -v test_boundary.py
```

`verify_public_report(report, sfc_results)` rechecks published numeric evidence against the current models/candidate and optional SFC report, without the source EXE or an emulator. `verify(source, workdir, sfc_results)` additionally verifies private executable bytes. The full verifier reconstructs the fixture in a fresh temporary directory and compares the EXE, manifest and Lua configuration exactly. It pins the owned SFC source revision, output schema, retained-span identities and numeric projection before describing a cross-CPU match. It does not independently rerun bsnes.

Final private run is `run06`. `run05` has the same executable identity; run06 adds per-case target-HP/result-guard observer checks. Earlier builds are development histories, not additive measurements. The hardened verifier accepts the final report byte-identically. Final source/model/candidate are unchanged after that run; runner hardening was host-negative-tested and does not change the emulator launch or fixture bytes.

## Identities and publication

- PS1 source EXE SHA256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- SFC source SHA256: `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`
- SFC final candidate bytes SHA256: `41d9d2cf097643f16dea0c730268027887c2eb8b367c0e4b82a96794f5daa0df`
- Private fixture SHA256: `e005dd5da2410c8ce487b786c9f86ea692f43a9f2db840d7c29e6b474ceb4879`
- Matched SFC CPU report SHA256: `56560336565989cb864c0c73fe736bbb320306f3ad87840f38eea8655070cb02`

Publish only self-authored source, this README, `final-runtime-results.json`, `skill60-source-evidence.json`, the two host test logs and `SHA256SUMS`. Native source spans are represented by addresses/lengths/hashes, not copied code. **Never publish `private/`**: it contains the 1572 copied original-code bytes and derived executable fixtures.

No new install, natural game run, disc/save load, existing card/snapshot change or permanent patch occurred. Maps, deployment, money and two-action policy remain outside this work. RNG ownership, live identity/stat/status mapping, resource consumption, complete special effects and natural end-to-end integration remain unproved.
