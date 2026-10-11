# Independent bounded combat-boundary review

Review date: 2026-10-11 UTC. This review reads the exact owned SFC ROM, PS1 EXE,
existing private fixtures/observations, and the self-authored models. It does not
install or run an emulator, change the source games, or create a binary payload.

## Verified arithmetic and caller boundaries

- SFC caller `$02D157` invokes action selection before normal resolution at
  `$02D15A`. The selected defend branch at `$02D6C2` is a 16-bit logical shift,
  so odd damage is rounded down before critical/heat.
- SFC miss returns at `$02DAD3`, bypassing both hit minimum and HP lethality.
  Heat takes the shared branch at `$02DB1F` without a critical RNG draw. Without
  heat, the reaction/limit difference is nonnegative; flag0100 optionally halves
  that byte, then increment wrap selects unconditional critical. Otherwise the
  raw RNG low byte is compared strictly below the threshold, not modulo 100.
- At `$02DB26`, 16-bit ASL carry and doubled values at least9999 both select
  9999. Noncritical damage has no local9999 cap. Zero-to-one is hit-only and
  precedes current-HP cap; equality sets kill. Artificial u16 inputs are marked
  separately from the established core domain0..10200.
- PS1 caller `$8009527C` invokes the full native base function and resumes at
  `$80095284`. The retained base tail applies prediction-half before ordinary
  min10/cap65000. Its explicit zero gate bypasses that minimum.
- The actual post-core slice applies soul×3 otherwise heat×2, unsigned
  floor(×15/10) critical, exact defend-mode logical half, special gates,
  positive1..9→10, mercy, then HP cap and result halfword stores. There is no
  second65000 cap. The separately opted-in absorption probe demonstrates u16
  storage truncation, not ordinary damage behavior.
- MIPS branch/load delay slots and caller register setup were reviewed. The
  self-authored116-byte candidate uses only allowed arithmetic/control
  instructions, preserves the declared GPR set, has explicit NOP branch/return
  delay slots, and has no memory store, JAL, or HI/LO operation. Its ABI accepts
  already-resolved hit/defend/critical/heat, not raw native game status.

## Direct saved-evidence checks

`sealed-saved-evidence-audit.json` records the final numeric and hash results.
The normal and Python-optimized executions of this audit must be identical.

- SFC:77 saved WRAM rows checked directly against the current in-memory fixture
  builder and published observations. The generated fixture exactly matches the
  saved private fixture. All22 retained spans, final frontend identity, completion
  markers, and unchanged HP observations agree. Normal/optimized saved WRAM is
  byte-identical. The77 consist of63 final boundaries,10 critical-selection cases,
  and4 executions starting with the unchanged prepared core.
- PS1:94 original-slice cases and183 standalone candidate cases checked against
  the saved manifest/observations, current model and candidate generator. All
  retained original slice bytes match the owned EXE. Fixture, manifest, observation,
  builder/model and candidate hashes agree.95 runtime identity checks and all
  neutral-adapter invocation counts are consistent. HP/result-guard and GPR
  preservation evidence is required by the verifier.
- Cross-CPU:77 SFC rows map to70 distinct final-input projections and match only
  damage and kill marker. This does not port RNG or native result flags.
- Comparison:13 declared-core model comparisons agree with the arithmetic above;
  their10 host tests pass normally and with optimization. They are not additional
  live or original-CPU observations.

The three special PS1 helper implementations are not exercised by the fixture.
They are explicitly replaced by neutral adapters. Original parameter builders,
resource spending, result consumers after this boundary, natural enqueue, and a
permanent gameplay splice remain outside these tests. The earlier damage-core
candidate and this final candidate are separate CPU exercises.

## Issues found and resolved during review

1. The PS1 tail initially accepted a signed-overflow HP sum. For core2147483647,
   currentHP1, maximumHP2 and the gap-clamp flags, Python predicted10 while native
   ADDU/signed-SLT semantics return65000. The non-overflowing contract now rejects
   that input after prediction halving; neutral large inputs remain supported.
2. The cross-CPU consumer initially trusted the SFC source hash/spans and a loose
   numeric schema. It now pins the owned ROM hash,22 retained span identities,
   unchanged flags, exact field order, integer types and array lengths.
3. Dangling symlinks for PS1 output files initially passed `exists()` guards and
   could reach the launch step. Every output and runtime directory now rejects
   symlinks before launch; run metadata also uses exclusive creation.
4. The live public-evidence verifier initially did not pin every unresolved-policy
   marker. Exact class, canonical candidate set, coefficient basis, hit/miss
   readiness and unresolved shield policy are now pinned and negative-tested.
5. The parent aggregate API initially verified computed cross-CPU values but did
   not compare its stored cross-CPU rows. It now reconstructs all77 rows and
   compares the complete projection plus source/fixture identities. The CLI and
   direct API both reject the row-tampering control.

All fixes pass explicit negative controls under normal Python and `-O`.
The independent model/static suite includes every u16 core value in both defend
states for SFC carry/cap arithmetic. That exhaustive host check is not described
as exhaustive CPU or reachable-game coverage.

Final host test counts per mode are15 independent,12 SFC,25 PS1,17 live-adapter,
4 terrain,10 comparison and11 aggregate:94 methods. Repeating them with `-O`
does not double that distinct-method count. The assembled public code and result
files match the producer snapshots; the two reviewed editorial-only differences
are recorded in `audited-source-hashes.json`.

## Live-adapter scope

The exact battle24 initial RAM and event capture identify Dratsche/DC soldier
attacking GM/Hayato for336, followed by GM/Hayato's326 counter. A read-only
reconstruction agrees with those saved final amounts. No fresh gameplay was run.

Native source consumers and existing private font previews independently confirm
PS1 terrain slot3 as 宇 and SFC decoded slot1 as 宇宙. The original status renderers
produce different slot orders, so a raw slot-number copy would be incorrect.
The PS1 tile24 label is 宇宙空間. Numerical coefficient preparation must remain
separate from a final live-port outcome.

The SFC popup masks a class byte with3F whereas combat indexes the full byte.
This difference was explicitly checked rather than assumed harmless. Original
first-scenario metadata selects tileset2; its `$05FB1C` RLE producer expands to
exactly256 classes in0..49. The reviewed class20 substitution also writes only
canonical values. All four canonical 宇宙 candidates24/36/37/38 occur in that
bounded producer and have hit/damage100/100. Arbitrary high-bit raw aliases are
unsupported and are not covered by the consensus. Exact target class remains
null; there is no all-map compatibility claim.

For the identified records at the observed diagnostic levels, SFC joint factors
are enemy95 and GM90; weapon-space factors and both size factors are100. This
supports prepared hit cores99/86. During review, the user explicitly chose to
exclude weapon upgrades from the target rules. Under that declared policy the
target uses SFC base weapon powers350/420, giving prepared damage cores325/357.
The original PS1 stage3 and its effective power500 remain read-only provenance;
they are not changed or imported as an upgrade bonus. This policy choice is
distinct from the source-derived arithmetic and terrain facts. Neither these
prepared cores nor the recorded native336/326 are an executed SFC-rules live port.

Skill60's half helper requires prepared robot+198 bit27, sourced from raw robot+9
bit4, and an active ID60..68. ID60 uses coefficient1 and can call RNG. The observed
equal native/base amounts do not establish permanently neutral behavior. SFC
defend is not an established equivalent of that shield ability.

Final adapter evidence and unresolved-policy checks are recorded in the sealed
review summary. Shield/final-rule adoption must not be silently filled with
defaults. Removal of upgrade menus/cost systems is an implementation-plan item,
not a completed change demonstrated by this adapter. Maps and deployment remain
unchanged.

## Publication boundary

Publish only the explicit allowlists and checksums. This review contains source,
derived numeric evidence, and hashes. It contains no copied ROM, EXE, RAM, font
image, executable, object file, or long original-code slice. The SFC source
package deliberately contains a few short labeled instruction anchors; the
review does not misdescribe that package as containing zero original bytes.

The low-level SFC frontend is intended to be called by its guarded Python wrapper.
Output alias tests cover the public extraction/build/run wrappers, not arbitrary
direct invocation of an independently compiled low-level binary.
