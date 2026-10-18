# Saber publication context correction

## Existing native evidence

Parent-run `private/saber-native-run002/runtime.log` contains an owned admission
with all completion counts zero, followed by `publish reason=flags` and no
fallback. Its binary SHA-256 is
`50c825e9fe23a474b18d4c506bb460880ae7014eaa5ab81d3d5b76975a7600a4`.
This proves the old adapter rejected at its exact publication-flags check.
It does not capture the current result word, identify the failing direction,
or establish commit/cleanup completion. No new runtime capture was used.
Run001's separate selected-weapon rejection is not grounds to relax admission.

## Pinned static source chain

- BOOT SHA-256:
  `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
- Selected weapon825 record `800308E0` and weapon783 record `80030616` each
  have source byte0 `40`; both selected 17-byte storage spans match
  `6fc716f72c527760f146c916d0dcca2e6283930c197e35fd8146823156f09acb`.
- The original builder at `800B85B4..800B85C8` derives selected prepared
  `+32` low2 from source byte0 shifted right6. Both selected sabers yield1.
- Original caller `80094510`, `80094518`, `80094524` reads that prepared
  field, masks bit0, and replaces result bit0. The bit describes selected
  weapon type; it is independent of the direction/actor role.
- Old GM spray784 instead points to `80030627` with source byte0 zero.
  Its result bit0 zero explains why the inherited spray pair used `{1,0}`.

The neutral/no-support route makes the full prepublication word exact:
`8009466C/70` clears bits4–5 after the owned evasion hook returns zero;
stores at `80094694`, `800946AC`, `800946C4`, `800946DC`, `800946F4`,
`80094724`, `8009473C`, `80094754`, `8009476C` clear the other bits1–14.
Admission rejects retained bit15. Support slotFF branches from `800947E8`
to `80094918`, bypassing the optional bit12 writer at `80094914`.
Thus each result word must equal1 at the `80095194` publication hook.
The correction retains an equality check; it does not accept a masked range.

Original generated source identities reviewed read-only:

- shard136 `b6dec2ba8b8eac8b180715ceed8a77aa0e7eeef006e7cbf65dc79bf727752c83`
- shard137 `25b851136b5eb18524ba1f626e5c00a25b1410014981474417b774c9d4f83683`
- shard148 `3d70fb835e6799a249493d3d22653ffbf78000db25c82ced04b8a86ac3df9db5`

No generated instructions or game-data records are copied into this document.

## End-to-end correction

Changing only the prepublication guard would be incorrect: the initial model
also supplied `{1,0}`, and the shared spray/lethal contract enforced it. The
saber-specific packet contract now uses exact `{1,1}` for its input, generated
packets and unchanged commit records. Shared packet arithmetic already supports
either context bit independently. Shared spray/lethal sources remain unchanged.
SFC neutral role flags `{0100,0}`, hit/critical draws and RNG transaction order
are separate and retain their existing semantics.

The original result damage stores at `80095758` are preserved. The original
post-loop normalization at `80094A50/54` only clears counter kill bit8 when
required and preserves bit0. This profile rejects any possible lethal result,
so neither kill normalization nor a new death path is added.

Descriptor flags have different writers and meanings: `80094CB4` clears their
low3; `80094D78..80094DC8` builds barrier fields; `80094E9C..80094EB0` builds
descriptor bit8 independently. The host never copies result context into them.
Original descriptor construction and original HP/resource stores remain intact.

## Regression and handoff requirements

Synthetic fixtures must model both prepared low2 and result bit0 as1. Tests
must reject the old GM result0 at publication, every nonexact result flag,
wrong prepared type, old packet context and cleared bit0 at original commit
entry/finish. Both hit and miss packets preserve context1; the SFC role flags
stay direction-specific. Every rejection leaves output/state/guest bytes intact.

For an incremental native rebuild, compile all six local translation units:
`runtime_bridge.cpp`, `runtime_owner.cpp`, `trial_model.cpp`, `cleanup_guard.cpp`,
`saber_source.cpp`, `saber_packet_contract.cpp`. Remove the previously linked
shared `sfc_lethal_contract.cpp` object. The eight remaining shared components
and four prepared saber shard objects are reusable after hash verification.
The preparer's source list now makes this substitution explicitly.

The parent must independently run the corrected build through the ordinary
manual saber menu, original commit and both cleanup returns. Success remains
exactly owned1/reference0/cleanup1. A pure/static pass is not native success.
