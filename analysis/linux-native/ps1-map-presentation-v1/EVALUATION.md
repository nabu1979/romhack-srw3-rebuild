# MAP feedback prototype evaluation — 2026-10-20

## Conclusion

The PS1 ordinary result calculation/commit can remain intact while original MAP number and HP-gauge renderers provide brief feedback. This is demonstrated for fixed first-story attack/counter, first-hit defeat/no-counter, and defensive/no-counter cases. It is a viable technical path, not a generally complete skip implementation.

At this assessment checkpoint the default local source and build are restored to verified v6 (`2a3d9585a3f57b8397e662042cc60d21292bf63c8e2d3b501ac04c884ed7a4b7`). The unverified class3 expansion is retained only as a private candidate and is not in the default source/build. No further state-machine extension is started pending this evaluation.

## Demonstrated

- Two fixed attack/counter pairs: same-binary normal-versus-Square bounded comparisons, including full captured actor/robot/pilot/ammo rows, funds/reward aggregates and immutable result flags/damage. Visible digits/gauges; both display trees retire before the single original89/05 commit.
- First-hit defeat: damage474, HP0, funds+300, attacker kill+1, experience/morale consistent with the normal path. One raw actor bit differs; static writer and drawing consumer identify precisely selected-actor blink phase. Raw mismatch remains in the comparison, not erased.
- Defense: same-binary run050/051, damage168, HP900→732, no counter, EN/ammo/resources/reward metrics agree in all six bounded categories. One display side and one original commit.
- Actual directional cursor response was verified by opened before/right/left screenshots after the two-hit route. Defense then accepted another Square in the same process (run052). That next encounter was unsupported for MAP feedback and used the existing no-animation path; it is not a successful second MAP display test.
- Latest source tests: O2, UBSan, ASan display/metadata tests, a single nonlethal/no-counter test,5732 binding checks and native linking pass. These host checks do not substitute for game coverage.

Timing examples are single host observations: defensive Square→visible next-prompt candidate2.164s (display1.763s); lethal2.935s (display2.545s); second two-hit5.103s (display4.607s). Other repetitions were slower. Load is measured separately. A candidate image does not prove immediate input readiness; enemy-phase activity may continue. No universal speed claim is made.

## Important remaining gaps

1. Admission is still a small set of pinned profiles. Miss, zero damage and other special classifications are not generally handled. Unsupported cases currently receive no new MAP result feedback.
2. A safe normal-animation fallback cannot be a direct cancel. Existing input lock and VM return ownership must survive until normal commit/outer exit and a fresh prompt. `FALLBACK_PLAN.md` identifies the additional original-decision, passive-animation and fixed-join contracts.
3. No authenticated readable MISS/evasion/zero text entry was found in the bounded existing MAP analysis. Original miss skips enqueue; zero skips the digits/gauge wrappers. Blocked effect39 cannot honestly be relabeled a generic miss. A complete UX needs an explicit display policy for these results or normal-animation fallback.
4. Original jumping digits are time-staggered, not a persistent result summary. Still-frame sampling does not capture all digits together. No custom result window or Defense label was added.
5. Original map background corruption predates this adapter. Physical audio, handheld/ARM performance, all weapon forms, substitutions/transforms and broader campaign state are unverified. SFC migration remains outside this work.

## One bounded special-class investigation

run052's next result contained primary3/damage335 and counter0182/damage165. Static code shows mask0180 is a two-bit classification, not two independent boolean flags. In800954B4→80098140, effective defense capability08000000 and pilot skill codes60..68 participate in a randomized success test. On success800954C8 halves the original calculated damage and800954CC..E0 sets classification3=0180. Its skill name is not authenticated. The checked helpers do not directly consume EN/ammo; original89/05 applies final damage and performs normal weapon consumption separately. Additional halving or consumption would be wrong.

A private v7 candidate permitted that exact classification for numeric feedback only. One ordinary replay from the saved pre-battle state instead produced counter2/damage330, so it did not exercise0182. No state/RNG writes or repeated random search were used. The candidate is unverified, its source/binary/result are preserved privately, and default public source/native build were restored byte-for-byte to v6. The additional run is not a half-damage validation success.

## Next work and recommendation

The next useful change is the safe unsupported-case fallback and subsequent-prompt rearming, before presenting this as general-use software. It touches the input/branch ownership interface, original-branch machine, native binding/bridge and tests (roughly five to seven source/test units), rather than the battle formulas or SFC tables. The core uncertainty is passive animation traversal followed by trustworthy fixed-join reacquisition. This is larger than adding another result flag but remains separate from porting all SFC combat rules.

Recommended next milestone: one deliberately unsupported case follows its original animation, commits exactly once, returns normally, then a supported next battle accepts Square and displays MAP feedback. Use the existing normal-control fixtures and same-binary comparison. Keep the existing guards and no-double-commit rules. Do not promise a completion date from the current evidence.

After that, choose or implement honest miss/zero feedback and expand result-profile coverage with targeted examples. Avoid a campaign-wide enumeration merely to obtain a first usable trial. The original user sequence remains skip first, then SFC all-map data mapping/exception assessment, then the owner's decision on remaining scope.

## Preserved recovery materials

The verified v6 checkpoint is also stored as a new private Drive archive `SRW3_private_MAP_display_checkpoints_20261020_0711UTC.zip`,35,501,943 bytes, SHA256 `d227cbe1e562c4eecdb109dd53f46de515a3455ece0d35fffc20fcd9fa351203`. It contains the v6 executable, corresponding restart states and evidence, and references source main e7e1555361de521c1faef94020ad695c8c90dc56. Re-downloaded bytes, all64 ZIP entries/CRC and manifest hashes agree. Originals, older backups and access permissions were preserved. The earlier0642UTC backup preserves v3–v5. This is verified recovery material, not a separate-machine execution test.
