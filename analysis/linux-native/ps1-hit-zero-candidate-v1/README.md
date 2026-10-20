# Hit-zero display candidate: not integrated

This is a private authored candidate prepared after v8 restoration on 2026-10-20. It is not the default runtime and is not a completed feature. No new third-party license grant is made.

The existing positive-damage display remains preserved. For a confirmed hit with zero final damage, this candidate schedules only the authenticated original pure renderer root MAP_EFF +16BF..16D1. It does not schedule a number, HP gauge, HP update or defeat handler. A live task or pending queue prevents retirement even after signal0. Root ownership is specific to the current zero or positive side, and the existing result/raw-row invariants remain checked. Hit/miss/absence of a counter still require the normal calculation owner to distinguish them; this display component does not infer hit from damage alone.

The supplementary HitMetadataLease authenticates the original hit descriptors1..4, restores exactly56 descriptor bytes, and verifies1696 referenced pixel bytes in four separate VRAM rectangles. It never uploads pixels. Existing bank3 palette authentication/staging is a required enclosing prerequisite. Whole-RAM restoration and corruption refusal are tested. The four rectangles exclude96 unreferenced padding bytes; those are not authenticated as original image data.

Source conversion was reconstructed from the approved UI input using original decoder80054538, image registration800DE0B8 and descriptor construction8005F334. verify_hit_source.py reads only the private input and existing test state and produces hashes/metadata. It does not publish image bytes. SOURCE_VALIDATION.json records the exact four original-resource-to-saved-VRAM equalities.

Remaining before integration/acceptance:
- Connect authenticated zero-hit admission without treating miss or absent counter as hit-zero.
- Integrate image/palette lease with the existing single normal result owner.
- Decide and verify a one-shot existing SE request without stealing an active sequence slot. This candidate does not play SE yet.
- Find an ordinary naturally occurring hit-zero checkpoint; the current fixed regressions do not provide one. No guest state or result will be rewritten to manufacture a passing battle.
- Verify real visual retirement, result/resource equality and actual directional input after the battle. Host tests are not this evidence.

The main runtime rebuild currently restores v8 unchanged. These files are isolated for review and do not change that in-progress build.
