# Phase81 finite field design (read-only inspection; no trial or source change)

## Findings first

- Row4's 60 differences at 8019D822–8019D83F and 8019F822–8019F83F intersect none of the fixed-address actor, resource, result, control, selected-source-table, descriptor, or 832-byte owner fields below. Their purpose is unclassified. No graphics/TIM/original-code investigation was performed. This is not permission to ignore arbitrary future differences.
- Preserve the existing native/resource/owner callbacks and their exact stage order. Replace broad snapshot equality only through an explicitly reviewed new route predicate; this report implements nothing and authorizes no execution.
- The six existing narrow route ranges total20bytes. The main_pool191460bytes and save_input/save_output7808bytes each are broad captures, not the arithmetic input contract. Record their exact differences without treating full-buffer identity as proof of, or a necessary condition for, this fixed arithmetic case. No meaning beyond their existing names is asserted for the two save buffers.
- Saved row41 supports the fixed actor/resource readiness profile and all38 selected original source-table spans (390bytes). It does NOT support actual-result flags3/2 or populated display HP at readiness: row41 result records and descriptor HP/maxHP are zero. Keep those later checks at their existing execution stages.
- The standalone40-byte source-stat table at8015DC80 differs from old saved row41/42/49 RAM. Its expected bytes come from the current frozen manifest/config and832-byte owner contract, not an old snapshot at that location.

## 1. Coldboot, immutable input, and owner epoch

Keep continuous_glue's PC=BFC00000, cycles=0, one coldboot, no snapshot/config restore, one input owner, fixed49rows/224edges/36900frames, exact row/frame identity, balanced button edges/no held button crossing a row or terminal, enabled observer handles, fixed event/log caps, and fail-closed stop. No reset/reload/jump/cache injection/resume path through the observer proxy. Owner is installed before native/resource observers and before the sole initial resume. Existing owner/DMA policy is unchanged.

Owner:8015D974–8015DCB3 inclusive (832bytes), with780code bytes and source table beginning8015DC80. Keep full832-byte identity/ownership watches; selected source bytes and code must not be reduced to the six route fields. This is distinct from unrelated main_pool8019141C–801BFFFF (191460bytes).

## 2. Minimal retained route fields and readiness

The six existing narrow ranges can retain exact row-specific saved values at the42 original state boundaries (rows1–41,49):

- pointer_unit u32[8013BD28]
- pointer_state u32[8013BD3C]
- pointer_scenario u32[8013BD40]
- result_side0_d4 u16[8013C114]
- result_side1_d4 u16[8013C10C]
- result_special u32[80157428]; existing glue names only its lowu16 as queue. Do not invent a meaning for upper2bytes.

All six agree at inspected rows4/41/49:8019A218,8019B9C0,8019141C,0,0,0. Row42 d4 values are325/357, so no zero-across-all-stages predicate. Preserve image captures, geometry and measured differences as evidence; do not report image equality unless actually exact.

Additional already-known control observations: queue u16[80157428], side_flag u32[80151450], queue_n u8[8015742E], queue_done u8[80157431], selector u8[state_pointer+12]. Saved row41 values:0,0,0,0,1; row42:0,1,0,0,1; row49:0,0,0,1,1. Only queue==0 at terminal is an existing explicit glue hard assertion. Side flag/count/done/selector are observed, not presently hard-checked by that glue. If promoted, label the new predicate and use stage-specific saved values; do not describe it as an existing guard.

Resource activation occurs only after row41/frame34500. Existing activate() checks resource instruction identities/store operands and four descriptor pointer identities. The following native raw_profile predicates are already required later at each actual damage entry/guard/SFC/return/pre-result-store/precommit; row41 RAM also satisfies them, making them eligible for an explicit readiness check without prematurely requiring result flags or prepared stack fields:

### Fixed actors and relations (all addresses hexadecimal)

Bases:u32[8013BD28]=8019A218 units;[8013BD34]=8019AC28 robot/raw;[8013BD38]=8019A6B8 pilots;[8013BD3C]=8019B9C0 resource state.

Enemy: actor62, unit8019A5F8, raw robot8019AEBC,row22, robotID224, pilot8019A7C0, pilotID322, level4.
GM: actor7, unit8019A288, raw robot8019AD36,row9, robotID211, pilot8019A724, pilotID170, level2.

For enemy/GM respectively:
- u32[unit]=2B161303/0F091403; u32[unit+4] modulo2=0 (only the existing mask, not wholeword equality); u32[unit+8]=65535.
- u16[robot]=224/211; u16[robot+2]=8/1; u16[robot+4]=0; u8[robot+6] modulo2=0.
- u16[robot+16]=FF16/FF09 pilot relation; u16[robot+18]=0 andu16[robot+20]=0 parts.
- u32[pilot] modulo1000000=00040142/000200AA; do not compare the unguarded highbyte. u8[pilot+9]=100 morale.
- HP u16[8019AED2]=800;u16[8019AD4C]=900. EN u16[8019AED4]=91;u16[8019AD4E]=80.
- Enemy u8[8019AEC3] modulo16=3 weapon upgrade; GM floor(u8[8019AD3E]/16)=0 weapon upgrade.
- Ammo u8[8019BB49]=8.
- u8[8013BFFC]=62 and[8013BFFD]=7 actor selection; u8[8013C0AC]=1 and[8013C0AD]=2 action/weapon slots.
- u8[80150391] modulo16=9 space mode;u32[80150CF0]=8016A618 as implied by existing tile relation;tiles u8[8016AADB]=24 and[8016AB1B]=24.

Resource contract relation:unit_address=units+16*(actor_byte modulo128); raw_index=u8[unit+2];raw_address=raw+30*raw_index. Ammo mapping is established dynamically by helper entry/mapping; managed index<18, address=state+18*unit_index+266+mapped_index;FF means unmanaged. Never infer every record in these allocation domains must equal a snapshot.

## 3. Source tables and ability inputs

Keep all38 selected original static spans byte-exact (390bytes), as listed in combat-field-evidence.json; every byte including bounded unnamed record gaps is part of this existing identity check. They cover the already-selected static records and pointer/growth/terrain inputs; no new semantic names are assigned to gaps. Saved row41/42/49 match all390bytes.

Keep all40bytes[8015DC80..8015DCA7] exact to current cfg.source_stat_bytes. GM level rows begin8015DC80; enemy rows begin8015DC90; row=base+4*(live_level-1). Selected GM level2 row8015DC84=(attack16,joint90,defense187); enemy level4 row8015DC9C=(attack17,joint95,defense173). u16[8015DCA0]=420 GM power;u16[8015DCA2]=350 enemy power. Live levels u8[8019A726]=2 andu8[8019A7C2]=4 select rows. Source coefficients: enemy attack49400 vs GM defense16830→325; GM attack52200 vs enemy defense16435→357. Preserve recomputation and live row/power register pointers, not merely these numeric outputs.

Descriptor pointer table u32[80052818,8005281C,80052820,80052824] must equal[8015A428,801557C0,8015D948,80156278]. At native pre-result-store/precommit require u16[p+16]=0 totalEN andu8[p+1A]=0 extraEN. Readiness pointer identity is already checked; row41 also supports the zeroEN values. Descriptor HP u16[p+0E] andmaxHP[p+10] are display observations, zero at row41, later populated. Keep separate from raw resource HP.

## 4. Each actual damage entry, preparation, return and result producer

Allowed callers remain8007C69C/8008D5A8/80093F0C/80094034/80095284. Only RA80095284 is actual; exactly2actual calls, no nested/unfinished invocation, no actual after commit. Other permitted calls use fallback, never SFC.

Actual order:
- Side0: attacker62,defender7,slot1,weapon825,result8013C110,flags3,expected325.
- Side1: attacker7,defender62,slot2,weapon784,result8013C108,flags2,expected357.

At entry check a0/a1/a2 ands3=result pointer, flagsu16[result], linked targetu8[entrySP+1C8]=255; raw_profile/source identities. InnerSP=entrySP-408. Entry/guard/core/tail identities remain mapped by existing cfg; guard8015D974, SFC8007B8B4,fallback8007B930,tail8007BA68.

At preparation/guard (offsets hexadecimal):
- SP=innerSP; s8=attacker,s5=defender,s4=slot,s2=defender,s3=SP+10+20*slot (20 decimal stride).
- u32[SP+404]=80095284;u32[SP+3EC]=result pointer;u8[SP+3D8]=0 prediction;u8[SP+5D0]=255 linked target.
- u16[s3+2C]=weapon;u16[s3+30]=500/420 preparedPS1 power. Weapon flagsu16[s3+32] bit100=side;u8[SP+37E+side]=76/84 selectedattack.
- u8[SP+379]=100 and[SP+3A9]=100 attack/defensemorale;u8[SP+3D0]=120 and[SP+3D1]=120 nativefactors;u16[SP+1DE]=100/80 nativearmor.
- s0=100 weaponfactor,s1=24 defendertile,s7=100 tilefactor.
- u16[SP+26] and[SP+2A]=attackerHP/maxHP800or900;u16[SP+1D6] and[SP+1DA]=defenderHP/maxHP900or800.
- Defense flagsu32[SP+364],weapontypeu8[s3+3E],weaponflags retain existing exclusion predicates for absorption/zero paths. Preserve these same captured inputs at tail.
- Saved stack slots SP+3E0..SP+404 and guard-preserved registers remain checked exactly as existing observer. Dynamic stack addresses are established only at actual callbacks; this report does not pretend row4 proved their later concrete addresses.

At SFC, a0/a1 point to the selected attack/defense source rows;t0 to selected power;a2/a3=100. At tail s1=325/357 ands2=51EB851F;both existing helper returns must be zero in order. Return restores SP,RA,s0–s8,gp andv0=expected. Outer stages retain unchanged s2 damage/resultpointer/flags through spirit,critical,defend,special gates,minimum,mercy. Barrier/shield/evasion each called and returned exactly once withv0=0; linked-builder/jump-table paths reject.

Original result stores:pre80095758 requires prior result+2/+4=0;after first at8009575C result+4=325/357;at80095760 result+2 and+4 equal amount. Exactly2ordered completed results. At precommit800957A8, primary remains325/357 anddisplay remainder+4 must be0;all raw precommit resources/source/descriptors still match.

## 5. Original resource writers, commit ownership, and terminal map

Keep exactly1commit,2iterations, no open/stale helper/count/pair context, exact instruction/store semantics, before/after pairing samecontext/frame andadjacent observed tick. Original guest writer only:
- HP80095A64→80095A68:iteration1 u16[8019AD4C]900→575;iteration2 u16[8019AED2]800→443.
- PrimaryEN80095C0C→80095C10 andsecondaryEN80095C4C→80095C50:iteration1 u16[8019AD4E]80→80;iteration2 u16[8019AED4]91→91. Both same-value writes required.
- Ammo8007A068→8007A06C:iteration2 u8[8019BB49]8→7, with live verified helper mapping and unchanged base pointers.
- HelperEN8007A0A8→8007A0AC is not an admitted writer in this fixed diagnostic; existing FF unmanaged andflag80 skip joins remain exactly guarded.

At row49/frame36900:all224edges consumed, no held buttons, native countsactual2/SFC2/completed2/commit1,no active call; resource7required writers complete, no pending pair/helper/commit; owner map checkpoint passes. Fixed HP575/443,EN80/91,ammo7;u16[80157428]=0. Preserve source/code verification and measured terminal route receipt. The commit return instruction alone is not map-return proof.

Do not reapply raw_profile's precommit morale100/selectedactors62,7 at terminal: saved row49 hasmorale101,selectedactors63,8,enemyunit+4 changed but its guarded lowbit remains0. Final resources use the fixed battle raw addresses, not newly selected actors. Saved final resultrecords areflags3/2,primary325/357,remaining0;descriptorprimary HP443/575 withmaxHP800/900.

## Scope and stopping condition

This design establishes known field/stage gates from existing self-authored observers/contracts and saved RAM only. It does not prove the meaning or harmlessness of unclassified pool differences, complete game-state equivalence, or success of a future trial. No emulator, test suite, original game code, parser, or guest execution was run. No existing source or authorization was changed. Any implementation/trial is separate work requiring parent direction.
