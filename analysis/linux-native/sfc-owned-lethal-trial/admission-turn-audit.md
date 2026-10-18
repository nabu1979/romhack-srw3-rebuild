# Admission after a normal turn: bounded experiment audit

## Observed boundary, 2026-10-18

The parent reached the next fixed Dra-C → GM encounter using the unchanged
initial Linux state and ordinary controls: one owned ordinary-hit/critical-counter
exchange, one explicit PS1 reference Dopp exchange, map return, and end player
phase. Existing `run006/enemy-next.png` shows enemy HP86/800, EN96/100,
level4, morale101; GM HP240/900, EN80/80, level2, morale102. The existing fatal
line is `site=admit reason=raw-profile`. The worker did not execute the game,
write a save, collect new guest data, or add a logging site.

**That reason does not identify EN as its cause.** In the previous adapter,
EN was first accepted/rejected by `model::prepare_owned`, whose error was
reported as `model-rejected`, after all admission raw-profile predicates.
Therefore there are two separate facts:

- At least one earlier raw predicate rejected the naturally reached encounter;
  the existing screenshot and generic error do not identify which one.
- Even if that predicate passed, the old exact EN91/80 requirement would reject
  the visible enemy EN96. An EN correction alone cannot explain this run.

The previous `(86,575)` hypothetical second-fight argument omitted the
intervening reference damage. In this actual route the GM has240 HP. A successful
ordinary enemy first hit would kill it, so the current runtime's deliberate
allied-first-kill rejection would remain appropriate after other admission
conditions were met. The value model supports first-kill packet semantics;
this runtime does not attest allied death cleanup.

## Classification-only revision

The current classification revision changes no acceptance predicate. The
existing single fatal line now receives fixed enum names identifying:

- script pointer, opcode, or dispatch table;
- actor slot, occupancy, row, record, or fixed-pair classification;
- selected weapon, whole unit link word, upper unit header, first-only position;
- pilot level, unit upgrade, selected weapon upgrade;
- reference HP, tile coordinates, terrain, scenario nibble;
- source table root, source table entry, mount, or result descriptor pointer;
- model live domain (including the unchanged EN91/80 condition).

Tests mutate one synthetic input at a time, check its exact enum, and verify
unchanged RAM, registers and owner state. All values stay inside the adapter;
there is no new RAM/PC dump or success-boundary report. Later unchanged-snapshot
failures retain the existing `raw-profile` classification.

## Source-derived energy transition

Read-only original generated shard141 contains recovery `800A1E94..800A2208`.
It scans occupied slots and obtains the prepared robot via800B627C.
At800A2090..800A20E8, prepared robot+0x19B low2 selects flat EN recovery
0,5,10,20. At800A214C..800A21BC the original code adds flat recovery and
floor(maxEN × terrain/carrier percentage /100), clamps to the maximum, and
writes raw robot+24.

Pinned BOOT data establish that both selected robot records have byte+8=0x81.
800B6AEC..800B6B00 copies low2 into prepared word+0x198 bits24..25,
therefore both have flat recovery5. The terrain recovery pointer at80050E0C
selects80051AE0; tile24's HP/EN percentage pair is0,0. Source maximum EN is
100/80. With ordinary tile24 and no carrier adjustment, the transition is
`min(100,91+5)=96` and `min(80,80+5)=80`.

The minimal proposed battle-2 energy domain is enemy91 or96 and GM80:
unchanged same-phase energy or one such normal recovery. Battle1 stays exactly
91/80. This is not a general0..maximum energy profile, not a claim that every
accepted91/96 value proves a particular turn count, and not a host recovery
implementation. Re-read actual EN at admission, bind it into the existing raw
snapshot, compare prepared EN against that capture, and require original commit
to retain it. Selected weapon EN cost and descriptor energy/effect fields remain
zero. Original95C0C and95C4C consume the already-zero primary descriptor+0x16
and opposing descriptor+0x1A respectively.

This energy domain is now implemented and passes O0/O2/ASan+UBSan pure tests.
The earlier classification-only build still rejects96. The updated model also
rejects carrier numeric2 explicitly: original800A0C98..800A0CAC sets that flag
and unit+5 without changing unit+8, so the old linkwordFFFF check was insufficient
to exclude carrier recovery. Prepared maximum EN100/80 is checked at+0x1C,
matching800B692C..800B6940 and the zero-upgrade path through800B8AFC.
Unresolved header/phase/script changes remain independent guards.

## One-time seed for the next connection test

A synthetic test seed may change the independent owned stream only at its
existing initial load. It never edits the saved guest state or resets per battle.
The wire codec is the existing160-byte little-endian SRW3RNG v1.

To make owned1 both miss and owned2 both ordinary hits, start pointer0 and64
zero u16 words, then set words9=99,10=99,12=100,14=100. Wire SHA-256:
`36e24834d942ec67c5838db0b2f2ae20c07791a15b2337ba5ca69b4916ab3f45`.

The first two hit draws99 miss, take no critical draws and advance pointer0→4.
The second pair draws0/100 then0/100, ordinary hits, advancing4→12. Intervening
reference encounters do not advance this owned stream. Existing `both_miss`
with later zero words instead gives two critical hits in owned2.

At live enemy100/GM101 morale, source recomputation gives ordinary damage324
and362; second encounter is nonlethal only if GM HP>324 and enemy HP>362.
Do not assume the reference Dopp result is unchanged after changing the first
battle's history. Actual current HP/morale/ammo must still pass all admission
checks.

For a connection-only test that needs two owned nonlethal outcomes for any
admitted positive HP, an all-miss four-draw stream uses words9..12=99, all
other words0, pointer0. Wire SHA-256:
`4c7955d37a1c63b3878f93d6a6f548c352c92da63864e4e0d9122561fce4b216`.
This advances pointer0→4→8. It establishes neither enemy death nor full campaign
correctness. No fixture was written by this worker.

## Run007 narrows the remaining rejection

The parent reran the normal route with the one-time first-both-miss seed and
classification-only O2 binary. Existing fatal reason is now `raw-unit-header`.
The next prompt shows enemy800/800 EN96/100 morale100 and GM564/900 EN80/80
morale100, with levels4/2 and selected Beam sabers. The adapter checks each side sequentially. Header failure on side0 would occur
before side1 selected-weapon checks, so this reason does not prove that both
selected weapons passed. A previous report claiming both had passed is
explicitly withdrawn. The UI label and numeric selector binding remain separate
questions; existing source comparison calls GM weapon784 a beam spray gun,
while this screenshot appears to display a Beam saber. Prepared ID784 validation
has not yet been reached in run007.

The row byte at unit+2 is identity and must remain22/9. Header byte+3 is not all
identity: original script/map handlers modify individual flags. The final revision permits only bit26 to differ on owned encounter2. Enemy
upper16 must be2B16 or2F16; GM must be0F09 or0B09. First encounter still requires
the exact original full words. Row, faction, environment bits27..28 and every
other header flag remain fixed. No broader mask or guessed post-turn header is
accepted.

The correct dispatch is outer opcode88 →8008FF00, table80122718,
subopcode0A →80093498. An early contiguous-table scan yielding6B crossed
a table boundary and is explicitly withdrawn. One inspected writer is8007C064: for its ordinary0/1 mode argument it assigns
headerword0 bit26 to the inverse of that mode and mapword+4 bit27 to the mode.
Its callers and combat consumers must establish the permitted interpretation
before this bit can vary. An initially suspected B627C bit26 consumer was a
separate unit+8 word, already excluded by linkwordFFFF; it is not evidence about
headerword0 bit26.

### Static weapon-label reconciliation

The pinned BOOT mount list and bounded name hashes agree with the existing
weapon-range comparison: GM slots0/1/2 map to weapon IDs782/783/784, whose
name hashes correspond respectively to Vulcan, Beam saber, and Beam spray gun.
Dra-C slot1 maps to weapon825, Beam saber. The fixed owned domain continues to
require GM slot2/weapon784, independent of any screenshot label.

Therefore an enemy-side header failure followed by an as-yet-unchecked GM
saber selection is a possible explanation of run007. The screenshot is not
proof of the numeric selector at the failed hook, and no display/selector bug
is established. After the header boundary is corrected, use the normal weapon
menu to choose the fixed GM Beam spray gun. If its selector or prepared ID does
not match, rejection remains required; never remap a displayed saber to784.


### Established bit26 writer and phase callsites

- Outer opcode88 selects8008FF00 at root table entry8011DE28. Its dispatcher
  uses table80122718; subopcode0A selects80093498 at80122740.
- 80093498 reads its next operand. Nonzero high nibble targets the selected
  slot; zero high nibble calls8007BFD0, which walks74 occupied slots and skips
  removed units. The low nibble is the mode passed to8007C064.
- For the ordinary modes0/1,8007C064 writes headerword0 bit26 to1/0 respectively,
  and mapword+4 bit27 to0/1. It leaves the header's other31 bits unchanged.
- Actual script88/0A/11 appears at80011F3A inside the already-pinned normal
  cleanup segment, and at80011ECB in its earlier selected-unit branch.
- Script88/0A/00 appears at80017040 and800170B4 in the ordinary phase scripts.
  These are static command sites, not proof that run007 executed either or
  an inferred future RAM value.
- Header26 is used by79918..799C0 for map sprite palette selection;8BBC4 and
  8C26C pass it to79890 for map display. The environment consumer894FC uses
  `(header >>26)&6`, which is bits27..28 and remains fixed. The selected
  prepared robot builder reads unit+8 rather than this header flag.

This supports a narrow readiness/display-state variation between complete
encounters. It does not prove which side/bit value was present when run007
stopped, or that exactly one turn elapsed. All accepted header bytes are freshly
captured and must remain unchanged through original calculation/commit entry.
Post-commit original script writes continue to own readiness changes; the host
adapter does not clear or set any guest flag. Death cleanup still checks the
same faction bits29..30, which this revision does not relax.

The tests exercise both admitted header26 states, reject every other byte+3
bit change, reject a first-encounter26 change, and reject any header26 change
after admission even if the alternative value would be legal in a later
encounter. Combined energy/header sequences run through the original-commit
adapter and both causal cleanup returns using synthetic memory only.

The original battle builder9426C reads actor row+2; its other relevant map
reads are +8 special state at94604 and faction mask60000000 around94B48.
Core helper94C70's terrain branch94F54..94F64 uses `(header>>27)&3`.
Thus the reviewed selected battle path preserves its row/faction/terrain
interpretation while only header26 varies. No global complement condition is
added between header26 and mapword+4 bit27: although7C064 establishes it at its
own return,93100/9321C..93228 can set header26 independently. It would be another
unsupported invariant to require that complement at every admission.

Validation: native O0/O2 and O1 ASan+UBSan each pass28,989 synthetic checks
(7,492 model,560 cleanup,20,897 runtime-owner,40 real-bridge host stubs); the
12 preparation regressions pass. No generated game code executes in these
tests. The existing11-site static source-verification report is byte-identical.

## Run008: later same-named encounter is not proved owned

The parent ran the v2 O2 binary with the one-time `miss_then_ordinary.rng`
fixture (SHA-25636e248...f45 above) and ended gracefully without a fatal error.
`confirmed_weapon_prompt.png` shows enemy HP800/EN96/morale100 and GM
HP564/EN80/morale101, with GM Beam spray gun. The later
`second_owned_after.png` shows enemy HP474/EN94/morale101 and GM
HP240/EN80/morale102. The filename is not an ownership assertion.

The same existing source evaluator gives second-owned ordinary damages324
and362 at morales100/101, hence a same-actor endpoint of enemy438, GM240.
Critical counter would be724, not the initial-morale714. Across the allowed
morale pairs100..102, ordinary counter damage ranges354..368. The displayed
enemy reduction326 does not match that owned contract. Original owned commit
also requires EN equal to its admission value, so EN94 is not an owned
commit-endpoint value for an EN96 admission. A later prompt can follow other
movement and can show another instance; screenshots alone do not distinguish
these possibilities.

The initial approved Linux state contains four occupied Dra-C robot224
instances. Their slots are62,63,64,65; the fixed instance is slot62/row22,
while slot63/row21 already has EN96 in that initial state. This is a read-only
fact about the pinned existing state, not a capture or claim about run008's
future actor slots. `frame_050.png` and `frame_090.png` visibly show a later
Dra-C prompt with enemy details hidden as `????`; it is not a Dopp prompt.
Same-name graphics and HP/EN therefore do not establish the fixed actor key.

The classifier owns only exact ordered keys62/22/224/322 →7/9/211/170.
Another Dra-C slot and row may deliberately use the experimental reference
route. Any key mismatch touching a fixed slot or row, reversed pair, or
owned eligibility failure remains fatal. There is no eligibility-to-reference
fallback. The existing run008 log contains no successful route record, so
the route and second-owned completion remain unknown.

### V3 outcome-only verification

Parent approved an opt-in host summary to resolve that specific ambiguity.
`SRW_SFC_LETHAL_OUTCOME_AUDIT=1` emits only admission/cleanup event,
owned/reference route, and completed owned/reference/cleanup counts.
`lifecycle_outcome.hpp` derives counts from existing host model epochs; it
introduces no guest reads, actor values, RNG values or mutable audit counters.
Admission is reported only after all admission checks succeed. Cleanup is
reported only after the original causal guard and `complete_cleanup` succeed.
The existing v2 bridge is retained in authored `.build` scratch and the parent
retains its immutable v2 binary/source snapshot. No admission, arithmetic,
resource, publication, cleanup, or source-splice rule changes in v3.

A third confirm in v2 was not used as a substitute proof: although a completed
owned2 makes `begin` reject subsequent admission, raw capture precedes that
check and its limit is currently a generic model-rejected result. The parent
ended run008 normally rather than infer ownership from an ambiguous failure.

V3 validation: O0/O2/O1 ASan+UBSan each pass29,018 checks, including69
real-bridge host-stub checks and exact output/default-off verification.
Preparation regressions remain12/12 and static source verification is
byte-identical. These execute only authored pure/stub code, no game runtime.

## Run009: two owned nonlethal completions established

The parent used unchanged v3 with the outcome option and the same
`miss_then_ordinary` seed. Its existing runtime log records, in order,
successful owned admission/cleanup, reference admission/cleanup, and second
owned admission/cleanup. The last event is `cleanup-completed route=owned
owned_completed=2 reference_completed=1 cleanup_completed=3`; exit0 and no
fatal rejections are recorded. This proves the narrow two-owned nonlethal
connection and causal normal-script cleanup. It does not prove enemy death,
whole-map completion, or campaign behavior. The route of run008's separately
named after-image remains unknown; the positive result comes from run009's
checked host model lifecycle, not a reinterpretation of graphics.

### Separate one-time counterkill fixture

A pure evaluator using the pinned source reader and existing lethal contract
validated the parent's seed: pointer0, all64u16 words zero except9=99,11=100,
13=100. The separate private160-byte fixture is
`lethal-fixtures-v2/miss_ordinary_then_ordinary_critical.rng`, SHA-256
`7122c75e6509b9609afcae92623edb1f6b4e44377e26110f885e9c30ddaa7125`.

Owned1 draws99,0,100: enemy miss, ordinary GM hit357, HP443/900,
pointer0→6. Owned2 draws0,100,0,0: ordinary enemy hit then critical GM
counter, pointer6→14. With **assumed fresh** HP443/564 and morales101/101,
the damage is328 and722 capped to443; final HP0/236, normalized flags3/14.
Those live HP/morales after intervening reference combat are not guaranteed.

Across all nine admitted morale pairs100..102, second enemy ordinary damage
is322..335 and GM critical pre-cap damage is708..736. Thus positive enemy
HP≤708 and GM HP>335 suffice arithmetically for counterkill, provided every
unchanged live/source/frame/weapon/resource guard also passes. The fixture is
loaded only once; reference battles do not advance this owned RNG. Existing
fixtures and original ROM/BOOT/state hashes remained unchanged. This is a
conditional test input, not proof of actual lethal cleanup or a production seed.
