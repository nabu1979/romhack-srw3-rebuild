# Dedicated native rifle trial build

Private experimental build, no new license grant. This builds one source-qualified
player-first Gundam rifle encounter from the verified new phase fixture. It is
not a product package, complete campaign implementation or combined Square build.

Eight translation units replace main, five generated game shards and the two
restore files in a frozen 449-object native O2 base. Seventeen authored components
are added. Original inputs and prior combined binaries remain preserved.
Generated game source and binaries are private outputs only.

The replaced game shards are pristine-original plus rifle hooks. They do not
compose every prior visual-skip hook; consequently Square is unsupported in this
trial and the harness sends only a normal one-frame Circle. The prior verified
SFC/visual combined build remains separate. Any later combined build requires a
new explicit composition and regression test, not reuse of this result.

Main reset notifications occur at actual session boot before clock reset and at
rollback apply. Ordinary disk-restore reanchoring retains the separate successful
blob receipt; ordinary host-pause presentation reanchoring and shutdown receive
no added reset call. Original main bytes can be restored by removing precisely
the declaration and two additions.

The control harness uses the copied new-phase slot10, the previously authenticated
ordinary_hits RNG fixture, composed screenshots, Circle and quit. It reads fixed
admission/cleanup outcome categories, not new guest values or observer logs.
A strict guard rejection or timeout is failure, never an unsupported fallback.
Build success is separate from run success and neither implies actual handheld
performance or full game support.

Read-only builder review identified and resolved a moved-main local-include path
problem: the exact prior main source directory is included, and its host inline
companion plus GL inline file are pinned before and after compilation. The final
review found no remaining source-level blocker for the normal Circle-only trial.
Main seam round-trip and changed-input rejection passed an independent local test.
The build result reports only tracked inputs unchanged, not a claim that every
implicit toolchain/library input is content-addressed. Runtime execution remains
a separate acceptance step.

## First actual run

All 25 new translation units compiled and 466 objects linked, with 441 reused,
8 replaced and 17 added. Input pins remained unchanged. Binary identity is in
build-validation.json. The actual first trial then refused at restore-commit
with the backend overlay/capture/compiler category, before any battle admission.
Exit86, admissions0 and cleanups0 mean the run failed. The exact source-level
restore/backend boundary is being investigated without new guest-value logging.
No successful rifle gameplay or final damage is claimed from this run.

Source review identified run001's cause: overlay_cache=true initializes the
loader (active=1), even when PSX_OVERLAY_AUTOCOMPILE_OFF prevents external
compilation. The new strict static-only guard correctly refused that configuration.
The existing overlay_cache=false path omits deferred loader/capture/compiler
initialization; their fresh-process inactive defaults satisfy the same guard at
restore and native callsites. No guard relaxation or runtime code change is used.

The second run uses a new config beside the original project game.toml, changing
only overlay_cache=true to false and preserving all relative-path resolution.
Original SHA-256: 0ace8bb38b609453a88359c6e97e650c52e7116187d252b613cd2119aebc041b.
Static config SHA-256: 5c7a46622b3054d13ec635fdc381cb32ddbb46916c2835ceaf924cbb53ceac86.
This source diagnosis is separate from the second run's result.

With static-only configuration, run002 passed successful restore and one battle
admission. It then refused at the evasion boundary, before publication/cleanup.
This remains a failed trial (exit86, admissions1, cleanups0). The composed pre-battle
image shows the intended Gundam/Amuro rifle and enemy-counter-unavailable fixture;
it does not establish an SFC result. See native-static-validation.json.

## Revision 2 actual run

The original writer proves prepared +39 is source byte2 masked to six bits,
not maximum range; prepared +32 selector bit8 comes from source byte1 bit4
and is distinct from the primary context bit0. Revision2 corrects these reader
expectations, authenticates actual selected source records and adds independent
original-instruction transfer tests. Actual ranges remain separately guarded.

The revision2 native build again compiled 25 translation units and linked
466 objects (441 unchanged). Its binary SHA-256 is
64a2eb868cb2c3da80f98f019637ba3e008e66f13e651e87b94dd9eae365767e.
Run003 admitted the battle and progressed beyond the former evasion rejection,
but rejected scan-enter at causal cleanup boundary/identity. Exit86 and zero
completed cleanups make this a failed trial. No final result, map return or
ordinary card save is established. The source-level cleanup contract remains
under investigation. No guest-value logger or fallback was added.

The runner's optional post-cleanup interactive mode accepts only bounded normal
button presses, bounded waits and composed screenshots; it cannot issue arbitrary
debug commands. Run003 failed before entering that mode.

## Revision 3 native gameplay

The original selected-actor cleanup path changes action flags and the map header.
Revision3 accepts only the exact statically derived before/after states with a
three-step causal VM receipt; arbitrary masks, reordered calls and other actors
remain rejected. Native run004 completed one SFC-owned rifle exchange, original
commit, cleanup and map return with exit0. The fixed original-commit endpoint
checks enemy HP75, player HP1500, rifle ammo9 and unchanged EN. The displayed
map was also inspected. Run005 repeated this successfully.

Run005's ordinary Save menu reported completion after creating system data on a
fresh test card. A separate card-only cold run001 then displayed that no map
save existed, so that first completion prompt is not evidence of saved progress.
The failed CONTINUE result is retained. Native battle success and card-progress
restore success are separate acceptance checks. Product boot RNG integration
and same-process card-load RNG continuity remain unconnected.

Run006 repeated the battle and executed Save twice; both completion screens were
seen and the second card image differed. Cold card-only run002 still reported
no map save, so a single system-creation-only explanation is insufficient.
The writer/loader boundary is being isolated against a previously successful
reference card. No host RNG persistence success or playable continuation is
claimed from these failed UI tests.

## Card-only continuation and fixture correction

The same rifle-v3 binary cold-loaded the older known-good reference card in
cold003. Static decoding then identified a fixture mismatch: the loaded PST
contained a cached allocated SYS directory entry while the actual newly created
card directory was empty. Original open-existing behavior wrote payload without
creating a directory entry. Both failed cards had valid payload checksums; their
completion screens did not establish a discoverable saved file.

Run007 instead copied the valid reference cards before loading the existing PST.
The rifle exchange and normal Save completed, with original source cards
unchanged. Separate cold004 loaded only those resulting cards, restored the map
and opened a normal unit menu, then exited0. No PST was copied or loaded in that
cold process. This establishes a normal card save/CONTINUE round trip for the
tested fixture. SFC host RNG persistence remains unconnected; subsequent battle
support and full campaign behavior are not implied. Earlier failed tests remain.
