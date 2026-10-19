# Native PS1 skip v7: bounded first-story validation

The original PS1 no-animation branch is selected once after the original calculation. The original shared postprocessing and result commit still execute. No guest result, HP, RNG, CPU PC or persistent animation-setting write is introduced. Existing UI-integrated disc remains unchanged. SFC replacement remains paused.

## Confirmed locally

- Player attack from the existing slot06 prompt: one Square accepts, calculates, branches and commits. Known lethal-hit damage474, actor HP/EN/morale, removal and ammunition match the normal fixed-frame run. v7 returns to map-side VM without a token failure.
- Enemy attack plus critical counterattack from slot07: known damage336/489 and both actors’ committed resources match the normal run, returning to the next reaction menu.
- After that skip, Circle displays the next battle normally. The first follow-up screenshot was taken during reconstruction; it was not misreported as final commit. Ordinary continuation subsequently verifies damage335/330, HP and resource commitment.
- A fresh Square at the next prompt is separately accepted. Counts reach calculation2, branch2, commit2 and completed1 without failure. Original battle terminal acknowledgement permits the new request; the first request cannot authorize the second.
- Continued normal and skipped next battles have matching known HP, EN, morale, ammunition and action-resource rows. The earlier EN difference disappears when both continue; full VM/RNG state equality is not claimed.

## Timing and remaining qualification

In single same-binary fixed120-frame-release comparisons, player load-request-to-map-candidate was about5.19 versus36.87 seconds, and the first enemy exchange about14.91 versus65.61 seconds. These include the release interval, host overhead, screenshot polling and audit logging. They are not exact input latency, a benchmark average, or handheld performance. v7 first-story samples are about5.11 and12.24–15.45 seconds. Original shared scenario/phase work remains; it is not removed merely to reduce a timer.

Current runs use x86-64 software video and dummy audio. Physical controls/audio, current v7 aarch64 build and real handheld performance remain unverified. Fixed first-story cases do not prove every campaign, special weapon, event or interrupted save path. No complete SFC implementation is claimed. Generated game C, binary and save data stay outside the repo; private recovery archives retain their paired builds and inputs.

The no-animation display remainder differs from normal animation consumption, while the authoritative committed damage and HP match. Full future RNG bitstream equality is not a new requirement; broader probability/continuation effects have not been established by these fixtures.

run028 attempted unsupported save slot12 and was rejected; it is preserved as a test-harness error, not counted as a saved result. run029 repeats with a fresh run and valid slot10.

A separate ordinary load of run030 followed by a three-frame Right input (run031) moved the visible map cursor. Existing map rendering artifacts remain; this is an input-response check, not full visual-correctness qualification.
