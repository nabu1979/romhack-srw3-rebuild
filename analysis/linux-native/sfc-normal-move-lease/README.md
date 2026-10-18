# Pure ordinary-movement candidate lease

Private authored prototype; no new license grant. This module validates the
finite original PS1 movement state changes described by the adjacent
`sfc-normal-move-action-source` contract. It is not connected to the game.
`native_ready` remains false and there is no battle, restore, seed or card API.

`begin` captures one selected actor and its map. The caller must authenticate
the original source and VM lineage, check pointer/root/scratch nonaliasing,
and invoke each transition only at the matching actual handler return:

- `origin_saved`: 88/00 has written the captured original coordinates.
- `destination`, `eligibility`: 88/02 parameter zero and the real 88/03 result.
- `planned`: 88/04 returned, BF00 equals the original path base, a terminator
  occurs within 4096 bytes, every step is one-hot and remains within 64×64,
  and the resulting endpoint equals the confirmed destination.
- `next`: 88/05 either removes origin occupancy and starts exactly one step,
  or inserts destination occupancy and applies the original EN cost.
- `tick`: raw zero preserves actor coordinates while interpolation remains;
  6001 requires both counters zero and exactly one coordinate increment.
- `cancel`: completed ordinary movement restores occupancy/coordinates,
  includes the exact actor OR04000000 and original EN restoration. The caller
  must then revoke the action candidate before unrelated menu continuation.

Every error preserves all semantic host state. Successful transitions only
replace fixed host values; they allocate nothing and never write guest RAM.
The original handler may already have changed guest RAM before a failed
postcondition. This module provides no guest rollback or guest-atomicity claim.

The finite subset starts with work/roster EN at most 999, no underflowing
cost, a destination empty or identical to the origin, and a bounded one-hot
path. Other valid original-game cases are unsupported candidates, not newly
forbidden game rules. The module validates **existing PS1 movement/cost**;
it does not claim the final SFC movement specification has been implemented.

The movement-completed fact is retained for zero-distance and out-and-back
paths. Coordinate equality never creates stationary ownership. Full map
occupancy and every selected-record byte are checked; only the precise
source-derived mutations are accepted. No generic ignored-bit mask exists.

`sh run_tests.sh` passes 322728 synthetic checks in each of O0, O2/NDEBUG and
ASan/UBSan. Tests cover all map-edge positions/four directions, repeated waits,
energy sentinel/cost, start/final/cancel, zero-distance/out-and-back, stale
sequence and bad identity/path/record/occupancy/result rejection. These are
host tests without game, original save, entropy or seed access. Native VM
composition and ordinary-menu reachability remain subsequent work.
