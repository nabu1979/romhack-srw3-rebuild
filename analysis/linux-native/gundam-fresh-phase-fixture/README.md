# Fresh player-phase stationary rifle fixture

2026-10-18. Private test provenance; no new third-party license grant. This is normal PS1-source gameplay, with the SFC experiment disabled. It is not a successful SFC-connected battle.

## Why a new fixture

The earlier slot10 had a high-level normal-operation report but no retained exact host button request sequence. Its contents alone cannot prove that Gundam had not moved earlier in the same action. The new run begins with the preserved turn2 map save, ends that player phase, defends through two GM encounters, and reaches the following player phase before selecting Gundam. This makes the no-movement claim a bounded normal-control test history rather than an inference from equal coordinates.

## Observed sequence

1. Load the copied original slot08; the original file hash is unchanged afterward.
2. The normal system menu visibly shows turn2. End the phase through its normal confirmation.
3. Select defense for both GM encounters. The visible HP is900, then732; no Gundam action is issued.
4. Wait for the original map sequence to return. Open and cancel an ordinary unit menu without choosing any item, move the map cursor one tile, and open the system menu. `fresh_turn_system.png` visibly shows turn3.
5. Cancel the system menu, open the unit list, select its first Gundam/Amuro row, then open that unit's action menu. Select attack directly, never movement.
6. Select the fourth displayed weapon, beam rifle. Its displayed row is not treated as the raw mount index.
7. The first Circle on the current friendly cursor does not produce a target confirmation. Move only the targeting cursor three tiles left and one up, then confirm the Dra-C target. This is the attack targeting mode, not unit movement.
8. The normal battle preview shows enemy800/800 HP,96/100 EN, counterattack unavailable; Gundam1500/1500 HP,100/100 EN, beam rifle. Save slot10 before the final battle-confirming input. No battle is started from this checkpoint in this run.
9. The copied-state process exits0. Its quit acknowledgement says busy/frozen, so that acknowledgement is not used as proof of shutdown.

## Retained evidence

`host-controls.json` contains all64 host command requests in order, with monotonic time normalized to the first request and screenshot filenames made relative. The private original request log and screenshots are hashed in `validation.json`. The trace is a request log, not a fabricated response transcript; successful load/save/control acknowledgements were checked in the execution results. The last quit acknowledgement was negative as recorded above.

No guest memory/PC logger was added. The harness only uses normal controller input, normal savestate load/save, screenshots and quit. Original saves and binaries were preserved. Use the actual checkpoint byte count and SHA in validation.json rather than an assumed fixed state size.

## Admission limits

This establishes the normal input history for this exact checkpoint. The production runtime must still authenticate the actual loaded blob, bind its successful restore generation, permit only the reviewed waiting/confirmation path, and re-read/check current actor/source/resource/prepared facts at the real admission boundary. An environment variable naming this save, a matching slot number or equal coordinates alone is insufficient. Save-time values are not substituted for later mutable inputs.

This fixture does not implement general movement eligibility, all campaign actions, SFC resource/graphics/menu consistency or a product save/restore policy. The earlier fixture and its evidence remain intact.
