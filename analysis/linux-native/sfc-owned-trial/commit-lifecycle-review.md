# Independent review: single-exchange commit lifetime

2026-10-18. Read-only code/source review, followed only by this review-document
write. The reviewer did not build, run the game, start an observer, modify
implementation code, or perform GitHub operations.

## Verdict

**No unresolved must-fix finding in the reviewed revision.** The change is ready
for the parent-coordinated isolated relink and fixed fixture validation. This is
not a claim that the new hooks have already succeeded in a real game.

The added transition is stage7 -> stage8 -> terminal stage9. It closes only the
original commit lifetime. It does not enable another battle, arbitrary HP,
lethal combat, savestate/rewind, or production RNG persistence.

## Reviewed source identities

| Authored file | SHA-256 |
| --- | --- |
| owned_trial.hpp | cd66b0e1bd229e50800617dce7d422de52189862d45e9a9aba1f39f1555c4e87 |
| owned_trial.cpp | 1bf852b76f8aecddcc9bfbd2ac762c930af117423e21a5900410234dcdc35ee3 |
| runtime_bridge.cpp | 69d13eafe602ddc639881d14524a6fd3f50006bc9b1becaef8cb6b4c14285e4e |
| backend_ranges.hpp | ee4a0638340594c6e3e0080ed8ba0dff259f603fe8878b799efc9e7fdc4e5810 |
| prepare_owned_source.py | 30ae0aeee6c09b35947c3c3c2da9e7db69e0cddaef0a50d8245f3a18ddd36059 |
| test_owned_trial.cpp | 98d883517f7f87310432141e20d3289d031a74092e533608879441ebcd47a09a |

The original private generated shards 136 and 137 still match their existing
pins `b6dec2ba...` and `25b85113...`; the reviewer checked their complete hashes.

## Finding corrected before this verdict

The initial commit-entry guard did not revalidate the nonlinked map-unit byte
at offset +8. The original commit invokes `800817EC` again, and that function
reads this byte before following a linked participant. A changed byte after
publication could therefore admit a different commit target and fail only at
the endpoint after guest effects.

The implementation now requires **both captured units' +8 bytes to be FF** in
`owned_trial.cpp:165`. The same named check remains at finish. The two-direction
mutation/rejection regression is in `test_owned_trial.cpp:113..117`, using the
existing state/RAM/GPR rejection-atomicity helper at lines 104..106.

## Checks confirmed

- `owned_trial.cpp:233..247`: entry requires issued pair, matching ticket and
  binding, fixed actor/result associations, nonlinked participants, caller SP,
  return 80093528, outer return 80069AF4, and the fixed 89/05 script identity.
  Stage8 is assigned only after all entry checks.
- `owned_trial.cpp:249..261`: finish validates the actual latched return,
  restored SP/RA/S0..S7/FP and saved frame slots, V0=6001, actor HP endpoints,
  final map bits, result amounts and unchanged authoritative RNG. It finishes
  a temporary owner, preserves binding/RNG/ticket1, then enters terminal stage9.
- `owned_trial.cpp:182..184`: single-use admission remains closed after ticket1;
  no stage9-to-stage0 transition was introduced.
- `runtime_bridge.cpp:85..102,128..135`: both new hooks use the existing C ABI
  exception boundary and reentry/backend checks. A nonzero stage, including 9,
  still requires both save/rewind blockers. Neither hook clears a blocker or
  writes guest RAM/GPRs.
- `prepare_owned_source.py:189..204`: entry is after the original slice check
  and before its prologue. Finish is after the restored-register tail, target
  latch, delay slot and deferred flush, immediately before the original
  interrupt check/PC assignment. Hook return values do not bypass original work.
- `prepare_owned_source.py:126..149,197..204`: the full pinned commit function,
  final tail, 49 dispatch associations and seven intermediate CPS transfers are
  checked. Removing only additions restores all original source bytes. Original
  store lines, including all 28 commit store sites, are preserved.
- `backend_ranges.hpp:8..16`: the 21 intervals contain the prior builder closure
  plus 934F4, 79FC4, 7CC54, 7CEA4, 7D210 and B61D4 at the independently checked
  extents. The surviving-hit helper 7CEA4 is included; only kill-bit-gated 95DAC
  is excluded by the fixed no-kill profile.

The one-shot completion line in `runtime_bridge.cpp:133` is an explicitly
permitted feature result, matching the existing publication status style. It
contains no guest dump and introduces no recurring observer. This clarifies the
design document's general prohibition on adding diagnostic loggers.

## Verification evidence read, not rerun by this reviewer

- `tests.log`: O0, O2 and ASan/UBSan each report 16,874 synthetic checks; the
  source-preparation suite reports 38 passing tests.
- `runtime-bridge-mock-tests.json`: 29 passing cases, with hashes matching the
  reviewed bridge/owner sources. It compiles the actual bridge against the real
  runtime CPU header and checks inactive behavior and early failure boundaries.
- `source-verification.json`: retained original bytes/stores, seven intermediate
  CPS transfers, 49 commit dispatch sites, correct final hook placement, and no
  generated source emitted by that verification run.

The runtime mock explicitly does **not** exercise an admitted-token runtime
backend/publication path, real guest writes, actual save/rewind exclusion, or
callback reentry. Its result must not be represented as coverage of those live
paths. Parent-owned isolated link and game fixture testing are still separate.

A missing normal tail leaves the transaction uncompleted; two semantic hooks do
not provide an immediate abandonment detector. A tail failure occurs after
original guest effects and has no rollback guarantee. These are the deliberate
limits of the single-exchange fail-stop trial, not newly enabled recovery paths.
