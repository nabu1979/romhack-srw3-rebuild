# Gundam rifle: player-first producer, commit and cleanup contract

2026-10-18. Authored static analysis of the exact UI BOOT, existing generated C and previously approved ordinary saves. No game execution, new capture, observer, guest write, original-source change or new license grant.

## Result and intended first profile

The ordinary slot10 route supplies a distinct **player10 → enemy62, rifle mount1 → FB** exchange. It must not inherit the old enemy-first GM owner. The source-qualified arithmetic is now available separately in `../sfc-gundam-rifle-arithmetic/`; it reports source/declaration arithmetic, not runtime admission.

The original semantic sequence is:

`89/04 → E0 → B0 → P0 → E1 → original secondary clear/descriptor completion → producer return → animation → 89/05 → original commit → cleanup`.

There is **no B1 and no P1** for the admitted FB action. There must be no synthesized secondary draw, result publication or resource store. A new owner can validate the original secondary zero at the producer return and before commit.

The first implementation can accept only the already-resolved nonlethal packet. Authenticated declared arithmetic gives core725/hit124 for this narrow role; ordinary hit leaves enemy800→75, while critical can be lethal. A lethal prospective packet must reject the entire admission with RNG/owner unchanged, without retrying until a favorable draw or falling back after any owned publication. This is a bounded development restriction, not a change to SFC critical probability.

## Evidence and time boundaries

UI BOOT SHA-256: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.

The prior authored report `../campaign-mapping-review/gundam-normal-setup-slot10.md` establishes:

- slot10 SHA `af772b282824fe967b77f873ffcc1e23fbcc1b22ea1d28ba49c4042086e053cc`: original confirmation wait, VM operand80011DCB, depth1, stack[0]=80011375. It precedes calculation89/04. Original Circle chooses the start branch; no input loops through the original wait.
- slot11 SHA `c965d50d808cce9c5dbebd7cf6159a79e79dd1cae135c5320a84e026009b7848`: VM operand800138B5, depth3, stack[80011375,80011E64,80013861], after animation return and before commit. Original PS1 primary flags02/damage564, secondary zero. Raw target HP800 and rifle ammo10 are still precommit.
- slot10 primary23/damage167 is retained from an earlier exchange. It is not the Gundam result and is not the prefix expected at the later publication hook.

The saved values identify a normal setup and corroborate script positions. Live admission must independently read the current actors, actions, resources, state, frame and source ownership; no save value is copied into a callsite. There is no static postcommit save in this series. The parent's ordinary UI report of800→236/map return is an original PS1 observation, not an SFC trial.

## Producer direction and context bit

`8009426C` stores primary8013C110 and secondary8013C108 into its frame, resolves two support slots, initializes the four descriptors, and loops direction0 then1. Selected slots are8013BFFC/BFFD; actions8013C0AC/C0AD. Exact source-bound identity is player10/row0/robot1/pilot181 and enemy62/row22/robot224/pilot322. Support, replacement, linked pilot and carrier paths require independent exclusion.

At `800944D4..80094524`, the original prefix clears result bit0 and, only for a weapon action, obtains the low context bit from the selected prepared weapon. The rifle source record's byte0 high2 field is0. `800B85B4..800B85C8` places it in prepared weapon+32 low bits, and `80094510..80094524` projects low bit0 into the result. Thus the new primary context bit is **0**, not the old enemy-weapon context1.

The prefix clears result bits1..14 and both damage halfwords at94700/9470C. Bit15 survives; reject it on both records before admission. Do not demand the retained entire old result be zero before this original reset. At P0 the narrow neutral prefix must actually be zero; only hit2, natural critical4 and the separately owned lethal8 may later be added. The nonlethal first version excludes8.

`80094930..8009493C` recognizes precisely FB/FC/FD using `((action+5)&255)<3` and skips9510C to94A00. For action1, `800949F8` calls9510C with direction0/other1 and primary result pointer. For secondary FB, no second call occurs.

### Helper sequence is asymmetric

The direct, neutral, no-support route reaches `8009461C→80097F44` in both iterations. FB is neither the explicit FC defend nor FD evade branch. The SFC-owned special-defense exclusion therefore needs a checked E1 as well as E0. Original97F44 can perform a PS1 trait draw for eligible parts/morale; it is not safe to skip ownership merely because the action is FB.

Descriptor builder94C70 checks its own action at94D10..94D1C. FB branches to94DCC, bypassing the barrier call94D38. Its second action check at9500C bypasses selected-weapon metadata/EN accumulation. Thus B0 is reached, B1 is absent. See `rifle-resource.md` for defensive-cost writes that can still target an FB descriptor.

### Original P0 stores and producer seal

Let E be the original9426C entrySP; C=E−7C0; U=C−1F8 at95194. Entry RA must be93528 under the original89 dispatcher. At P0:

- direction0/other1, result8013C110, saved9510C callerRA94A00;
- U+1FC is the opposite primary descriptor; U+208/+20C identify the attacking prepared robot/pilot; U+210/+214 identify defender; no support slot;
- original computed-prefix flags0, bounded unchanged source/raw ownership and neutral prepared values;
- all four descriptor EN/special cost fields must remain supported/zero.

A prospective publication supplies only result flags and S2 damage. The wrapper uses original write-half handling for flags, then continues to original95758/9575C, which write display+4 and commit+2. The original epilogue remains responsible for register/SP restoration and return94A00. No host HP or ammo write is introduced.

The complete second iteration then performs its original zeroing and nonweapon descriptor path. At producer return94C68, require the same restored frame/callee registers, return class6001, unchanged primary commit record, secondary flags0/commit0/display0, and all four final descriptor costs zero. This is the earliest complete no-counter seal after P0. P0 itself is too early to validate the secondary reset for this exchange.

Primary display+4 may be consumed during animation; +2 persists for commit. A display value0 alone proves neither commit nor cleanup.

## Player-first script ownership

The original outer call at11372 uses operand11373+0832→11BA5 and pushes return11375. The admitted89/04 at11E4F has operand11E50, depth1 and that exact prefix. Its animation call at11E5C returns to11E61. The map reconstruction nested calls explain slot11's depth3; they are not the commit depth.

The later05 at11E87 uses operand11E88+0061→11EE9 and pushes return11E8A. Consequently:

| Boundary | Operand / expected VM stack |
|---|---|
| calculation89/04 | 80011E50 / depth1 [80011375] |
| original commit89/05 | 80011EEF / depth2 [80011375,80011E8A] |
| original enemy-removal90/07 | 80011F47 / same depth2 prefix |
| return08 at11F50 complete | next operand80011E8B / depth1 [80011375] |
| return08 at11E94 complete | next operand80011376 / depth0; next opcode12 |

The late return does not by itself assert that an interactive map menu is already ready. It is a causal original-script terminal landmark. Enemy-first depth6/7 and outer173B1 are inapplicable. Original89/05 uses the same subdispatcher93528/outer69AF4 structure, but the live VM prefix must bind this new path separately.

## Commit and narrowly allowed changes

`rifle-resource.md` proves the one original ammunition call/decrement, including miss and primary kill, and the independent EN descriptor stores. One successful owner must authorize one original957A8 entry only, then require its unique95DA4 return before cleanup. The ordinary commit is not idempotent; repeated HP/ammo endpoints are not sufficient replay protection.

For the first nonlethal, direct, no-support/no-carrier/no-linked-pilot profile, the immediate endpoint contract is:

- player HP unchanged; enemy HP equals admitted HP−primary commit damage and remains positive;
- both EN unchanged, with all relevant descriptor costs verified zero before/after;
- selected player resource map0 n→n−1, n in1..10, even on miss; independently bound other managed cells unchanged;
- both selected map flag words become entry value OR20000000, not an all-fields-unchanged check;
- hit-related morale follows the original opposite-side list. At95C04 t0 is resolved slot[1−direction];95C94 passes it to7CEA4, and95CF8 increments listed pilots below150. With primary hit, secondary FB and a separately verified closed single-pilot/no-attached-child graph, player morale stays100 and enemy morale becomes101. With miss both remain100.

The no-attached-child condition is substantive:7CEA4 can enumerate further unit entries with map bit4 and parent slot matching the selected target, and7D210 follows pilot+8 links. Merely checking the two selected units' own link bytes cannot prove that only two pilot rows may change. A trusted future reader must close this graph or retain a broader separately proved writer contract. Do not repair morale to the expected values.

For this direct, no-refill, nonlethal **immediate**95DA4 endpoint, an additional fail-closed guard may compare both captured persistent18-byte resource rows: only player index0 decreases1; all other35 bytes remain unchanged, including any unselected FF bytes. B81E4..81FC initializes a separate stack-local18-byte weapon-to-resource map, not the persistent rows. The two actual refill stores require actor-bit80, which this route excludes. This strengthens the narrow endpoint check without claiming row invariance through later cleanup/recovery.

Nonlethal original removal must not retire either selected actor. For future lethal support, the original8C2D8 removal scan can clear enemy map occupancy, robot ID and linked pilot IDs. Therefore post-removal identity must use an admitted causal receipt, not require alive IDs to survive. The first owner does not implement lethal removal/reward/experience.

## Minimum new owner/runtime contract

1. Reauthenticate source through the new arithmetic entry; never accept a mutable audit/output object as an authenticated token. Preserve its explicit resolution declarations and permanently held runtime readiness.
2. Admit one current, ordinary stationary player action under exact scene/revision/tuple/mount/range/environment/resource/role context. Prove native code/table ownership, no unsupported backend/interrupt/reentry/restore state, and graph closure separately. Saved-state facts and caller booleans do not authenticate this.
3. Copy RNG for preparation. Reject any unsupported/critical-lethal result before publication with all outputs unchanged. No rejection-driven reroll.
4. Bind E0/B0/P0/E1/producer-return in order to one opaque token, exact original frames and selected actors. Only P0 emits a write proposal; no B1/P1 completion shortcut and no secondary store.
5. After publication any guard failure stops the trial. Do not return the remainder to original PS1 combat arithmetic. Keep original delay-slot, CPS, memory barriers and epilogues.
6. Bind original commit once, validate named current endpoints and legitimate original changes, then require the ordered player-first cleanup landmarks. No new admission during animation/commit/cleanup or after the initial one-shot terminal.
7. Active save/load/rewind is unsupported until owner/RNG/guest transaction serialization exists. Changing generation invalidates the token; it does not make partially committed guest state safe to replay.

Pure tests can establish this model's state/guard behavior, not live provenance or actual guest execution. A later private native integration needs its own source-pinned reader, splice coverage and regular approved gameplay verification. No original runtime or GM owner is changed by this document.

Machine-readable input/span identity is in `source-evidence.json`. The file stores hashes and semantic labels only, with no instruction arrays, ROM/RAM/save data or generated C.
