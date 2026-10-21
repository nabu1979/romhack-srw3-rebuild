Current verified result: see FINAL_CONTROLLED_PAIR_20261021.md. The observations below are the preceding fallback/positive-only checkpoint, not the final sound-attested outcome.

# Stationary controlled-input paired results (2026-10-21)

Not natural campaign progression. Pilot level was independently controlled earlier; normal UI then moved, healed, waited and reactivated てかげん. Final independent HP10/HP11 copies alter only target raw HP from the same stationary confirmation state. Original states and game calculation are unchanged. See STATIONARY_INPUT_MANIFEST.json for exhaustive input differences and hashes.

## Same-binary comparisons
Binary SHA256 d01adf95abb787f5d8fcd27e7ba884b4f0a0a10e8288ebd80498071e1b2f2d20.

- Runs091/092 HP10 normal/Square: actual actions1/0, flags3/3, damage0/446, both return MAP and exit0. Square correctly falls back to original animation; **zero renderer not validated**.
- Runs093/094 HP11 normal/Square: actual actions1/0, flags3/3, damage1/446. Square admits `getter_tomahawk_graf_melee_v1` source identity, epoch3/receipt1/calculation1. Both number roots observed; display retires166 ticks; metadata restored before normal commit. Both return MAP and exit0.
- Each independent pair comparison has actors, money, money aggregate, experience aggregate, action-resource byte and immutable result records equal. See stationary-hp10-comparison.json and stationary-hp11-comparison.json. This is bounded state comparison, not all campaign state/RNG or audible output proof.

## Remaining zero-only boundary
Read-only diagnostic runs095/096 preserve the same input and admission conditions, adding only rejection logging. At branch: root hash, number metadata, hit metadata validate. Sound fails solely because sequence slot0 tag80156A1C is0001 (normal confirmation SE1), notFFFF. Mapping80156A14=0, count80156A10=57, SE15 pointer8015664C=801AC4E8, bank80156A2C=0 all match. Input-time slot wasFFFF.

No slot/tag/handle edits, forced stop, result writes or relaxed sound guard were used. The original sound request lifecycle needs review to determine a safe next step. Positive profile is proven only for this exact authenticated source identity; zero render and zero SE remain unvalidated. Read-only reviewer requested for lifecycle/ownership boundary.

Drive ZIP unchanged. No current pair source/report externally published yet.

Further bounded read-only diagnostic run097: slot0 handle=1, play-state table entry8015CE5C points to8015BE28, byte+14=1. SE1 is still playing at branch, not simply a stale tag. Original helper800F1E2C is a play-state getter; original80056DB8 may clean completed sequences through its own path, while80057070 forcibly stops all slots and is unsuitable here. No sound lifecycle contract change implemented. Reviewer is checking a safe original allocation/wait boundary before any next implementation.

## Bounded design review and stopping boundary
Independent review confirms the original allocator skips active slot0 and can choose free slot1. A safe extension is not merely accepting any free slot: require the narrow SE1-in-slot0/free-slot1 state, recheck immediately before the one SE15 call, attest actual query/cleanup/selection path, permit completed-slot0 reuse only after actual getter0 and original cleanup, reject all-slots-occupied forced reuse80056ED4 before side effects, and verify unselected tags/handles unchanged. Natural sound state completion is not a failure by itself. No forced stop or tag clearing is acceptable.

The existing candidate cannot enforce this contract: its hooks wrap VM dispatch/return in generated shard122 and the combat branch, not sound helper blocks in shard116.80056ED4 is an internal label/goto and does not reliably return through an existing dispatch hook. Generic debug_server_cyc_observe is diagnostic, not the required scoped fail-closed guard. Therefore **new sound path remains unsupported**. No new allocator support or branch waiting was implemented. Implementing it would require a separately reviewed, limited generated-shard116 block-attestation hook and object rebuild; no broader runtime rewrite is proposed.

No user save preparation is required to resolve this development boundary. The stationary fixtures and positive/negative controls already establish the actual calculation and narrow pair compatibility. Current limitation is sound ownership/lifecycle attestation, not inability to reproduce real computed zero.
