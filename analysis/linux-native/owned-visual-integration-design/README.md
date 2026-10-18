# SFC owned-v4 plus visual wait-v3: integration plan

2026-10-18. Static assessment only. No runtime, generated input, object, binary or saved state was changed. No combined binary has been built or executed.

## Conclusion

The existing ordinary-hit first GM / Dra-C exchange can be combined without a new combat profile or guard relaxation. Use the frozen visual wait-v3 O2 binary/object map as the build base, add the unchanged SFC owned-v4 components and replace only shards 136 and 137. No new runtime implementation or ABI change is required.

Two semantic hook positions overlap: original commit entry and its unique normal tail. At both positions the required composition order is **SFC owned guard/transition, then visual notification**, then the unchanged original guest continuation. The declaration insertion also shares a byte position but has no execution ordering effect.

In-memory composition was checked against both pinned preparations. Removing all visual additions reproduces the existing owned-v4 shard 137 exactly. Removing all SFC additions reproduces the existing visual shard 137 exactly. Every original guest store line is retained. Details and candidate combined-source hash are in `composition-proof.json`; generated C was not emitted.

## Exact result-domain intersection

Visual admission still requires primary RESULT exactly 3 and secondary RESULT exactly one of 0, 2, 6. SFC owned uses the same RESULT encoding, not the separate descriptor encoding.

- Existing ordinary_hits fixture produces 3/2, damage 325/357, final GM575/900 and enemy443/800. It is the first positive combined target.
- Existing both_critical fixture produces 7/6. Visual's primary-3 guard rejects suppression.
- Existing both_miss fixture produces 1/0. Visual's primary-3 guard rejects suppression.

Thus the current contracts admit secondary miss/ordinary/critical only when primary is ordinary hit. The existing three symmetric fixtures do not cover all of that intersection. Do not add a new RNG fixture or broaden primary flags in this integration task. Critical/miss calculations can remain enabled and finish normally with visible animation, but they cannot be reported as successful visual-skip cases under unchanged guards.

The prior visual-only GM564 endpoint is not the expected combined result. Compare the combined run to the same SFC ordinary fixture; do not require the PS1-only result screenshot to match.

## Why the two owners can coexist

- The Square edge and VM/input ownership are established before SFC calculation. The visual input splice adds only its already-approved normal-confirm bit when the existing request contract accepts. PS1 still owns the selected attack/counter actions; no SFC counter policy is introduced.
- SFC admission is at 9426C, then its original helper-bypass and publication protocol runs inside the 89/04 calculation. Both packets are sealed before visual animation admission at 70/05. Visual has no hook inside the bypassed helpers or publication blocks.
- SFC publishes result halfword and S2 damage; original descriptor/result stores and return frame remain authoritative. The visual decoder does not require the old PS1 damage or RNG. It reads the resolved result flags at animation admission.
- SFC save/rewind blockers are set before visual begin and remain set through its terminal stage9. Their runtime setters do not increment the visual timeline or cancel its pending request. Visual capability rejects open rewind/pause/UI capture, but does not reject the title's blocked-save flags. Ending/cancelling the visual scope does not clear either blocker.
- Scoped wait compression only touches the already-proven PsyQ wait loop during the output lease. It does not bypass an SFC hook, result publication, HP/EN/ammo writer, or cleanup instruction. Its event bounds and canonical SPU/CD/GPU behavior remain unchanged.
- The two bridges use separate C symbols, separate host state and separate exclusion guards. Existing native-source checks remain independent and mandatory. Host title-health registration remains solely the visual decoder's existing callback; no callback chaining or additional observer is needed.

## Shared commit ordering

At 800957A8, after the original slice check and before SP -= 0x208:

1. SFC commit-enter validates the published pair, identity, source/backend, current actor/result endpoints and save/rewind blocks, then enters stage8.
2. Visual COMMIT_ENTER validates its active lease, VM occurrence, depth7/prefix and saved-register frame, then enters committing.
3. Run every original commit instruction and CPS transfer.

At the unique 80095DA4 JR tail, after restored registers/SP, latched return, delay slot and deferred cycle flush:

1. SFC commit-finish validates the original HP/resource endpoints, restored frame, unchanged RNG and pair identity, then enters single-use terminal stage9 and prints its existing completion line.
2. Visual COMMIT_TAIL validates the same original normal return, then performs its existing quiet SPU catch-up/output flush and host resume.
3. Retain the original IRQ check, cpu.pc assignment and CPS return.

SFC failure remains exit86 with no PS1 fallback. Running visual normal-end first could emit a successful visual endpoint before an SFC endpoint rejection; avoid that misleading order. A visual refusal/cancel remains output fail-open and must not cancel, roll back or reset the SFC owner. An original normal tail is still not proof of outer map return; that remains a visible acceptance check.

## Preservation and limitations

Preserve owned-v4 binary 8cf2f0c50490039adaa9160880f94f58ee5333390eafc02339032d14e3a26ff0, wait-v3 binary 40eac7d0d0f393a5812ba07ba6b5925697840f20fe76d28d40528da4879a9a76 and normal binary a7d99fbf3a3cd0943dd7fe92694e66c3d16f3eb5e8cf40a80d105e481b915a12. All three were rehashed during this review. Every source recorded by the owned-v4 build also still matches.

The SFC trial remains one exchange, explicit synthetic RNG fixture, stage9 terminal, no save/rewind serialization and no subsequent admitted battle. Visual remains software SDL2, exact current route, primary3, nonlethal secondary0/2/6 and native-notification gated. Complete loaded-animation branch interaction/termination and audible output cleanup remain unproven. Current combined feasibility is static, not an assertion of combined runtime success or speedup.

See `patcher-build-plan.md` for the proposed implementation and acceptance gates. New integration files should have no new license grant; preserve existing third-party/authored headers as they already are.
