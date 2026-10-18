# Initial fixed-pair GM saber counter trial

Independent authored implementation of the action described in
[`../gm-saber-counter-candidate`](../gm-saber-counter-candidate/README.md).
The existing spray/lethal profiles and their results remain unchanged. This
profile permits exactly one initial fixed-pair, nonlethal encounter. The parent-run native run002 reached admission after ordinary manual saber
selection, then correctly stopped at the stale publication-flags guard. The
source-derived correction below has not yet completed a native trial.

## Exact scope

- Original enemy slot62/row22/robot224/pilot322, PS1 weapon825/slot1/stage3.
- Original GM slot7/row9/robot211/pilot170, manually selected PS1
  weapon783/slot1/stage0.
- SFC unit135/pilot161 alias169/weapon51/mount0 and
  unit115/pilot20/weapon51/mount1; displayed levels4/2.
- Initial HP800/900, morale100/100, EN91/80, original positions(3,19)/(3,20),
  Manhattan distance1, original scene nibble9 and typed space scope.
- The original neutral, no-parts, no-machine-upgrade, no-carrier/mapflag4 and
  no-linked-target restrictions remain required.
- No unrelated reference, second encounter, reduced-HP case, reversed pair,
  automatic weapon selection or new death path is admitted.

An identity, source, selected-weapon or eligibility failure rejects before
publication. It cannot select another route or silently return to PS1 rules.
The original manual counter menu remains the source of the selected slot.

## Source and action proof

`saber_source::verify` verifies both complete original SFC and current UI BOOT
hashes before decoding. It authenticates the exact terminated mount lists,
selected record, source legality/resource metadata and actor selections.
The separate source seal binds both revisions and this profile name. Shared
pilot growth, neutral machine preparation, terrain coefficients and arithmetic
are reused without changing the old fixed-exchange selections.

Both directions are freshly recalculated from those decoded actors. The
source-derived ordinary core/hit checks are325/99 and294/96. The critical
upper bounds650 and588 remain strictly below initial defender HP900 and800.
The model independently rejects any outcome requiring death cleanup.

Candidate legality is the fixed manual-counter portion of the SFC counter
path: incoming and selected attributes80 clear, actual unconditional mount,
distance within source upper range1, space rank7 intersecting the established
target mask0038, resource group8, base EN0 and qualification threshold0.
It does not import AI policy40 winner selection, two-shot preferences or
ordinary attack-menu movement rules. Live coordinates and ordinary caller/
action context are checked by the adapter, rather than supplied as an
unverified `eligible=true` input.

## PS1 prepared and original writer contract

The GM selected source pointer is8002C998→80030616, with mount800250CA.
The raw snapshot binds slot1/stage0 and the new record; the backend additionally
compares that selected17-byte record against the pinned BOOT. Prepared checks
require GM power350, type low2=1, selector bit100 clear, source byte39=1 and EN0. Enemy
prepared power500 remains the original PS1 stage3 consistency check. These
PS1 powers are never SFC damage operands.

Both PS1 selected saber groups are0, so the original resource-map builder
leaves their slotsFF and80079FC4 skips its sole ammo store. The original commit
also supplies the existing bit80 that suppresses that helper's EN store.
The bounded neutral SFC attributes0040/capability0 exclude the reviewed
extra-EN special paths. No new resource writer is introduced.

Both18-byte resource rows are captured and must remain unchanged through
original calculation/animation up to commit entry, as in the earlier fixed
trial. At commit boundaries all four related descriptors' EN/effect fields
must remain zero and raw EN must equal the admitted91/80. The existing GM
spray resource cell is additionally conserved at commit finish; its value is
not saber eligibility and may be0..255. No whole-row post-commit invariance is
claimed. No resource value is restored or replenished by the host.

P0 publishes the first source-owned packet and commits the pair's after-RNG
once. P1 publishes the cached second packet. Original result stores,
descriptor construction, animation and HP/resource commit remain in place.
The copied v4 causal guard still requires the removal scan to find no dead
enemy, both original inner/outer08 returns, and the calling opcode decode.
Only then does the model enter its one-owned-complete terminal. A later
combat admission rejects.

## Dedicated connection

Enable only:

```
SRW_SFC_GM_SABER_TRIAL=fixed_pair_gm_saber_counter_v1
SRW_SFC_SABER_OUTCOME_AUDIT=1  # optional, host outcome counts only
```

Leave both `SRW_SFC_OWNED_TRIAL` and `SRW_SFC_OWNED_LETHAL_TRIAL` unset.
Supply the existing explicit `SRW_SFC_OWNED_ROM`, `SRW_SFC_OWNED_BOOT` and
`SRW_SFC_OWNED_RNG_FIXTURE`. The test RNG is read once, with no reset between
packets. No production RNG initialization policy is claimed.

The optional summary retains only event/route/completed counts. Successful
completion is `route=owned owned_completed=1 reference_completed=0
cleanup_completed=1`, after all strict boundaries; admission alone is not
success. No guest values or extra input logging are introduced.

`prepare_saber_source.py` uses the hash-pinned v4 preparer read-only, proves
original-byte/store preservation, and gives its authored hooks an independent
`srw_sfc_saber_` prefix. Verify with the original BOOT, dispatch and shards122,
133,136,137 plus `--verify-only`. Preparing copies additionally requires
`--components-root public` and a nonexistent explicit private output directory.
It never installs them or executes the game.

A separate native build replaces those four prepared shard objects and links
14 components: six local source/packet-contract/model/owner/cleanup/bridge
translation units plus eight existing arithmetic/source helper components.
The local `saber_packet_contract.cpp` replaces the spray-specific shared
`sfc-lethal-contract/sfc_lethal_contract.cpp`; do not link the old contract as
the saber model. The four prepared shard contents are unchanged from saber v1. Do not combine
another owned bridge. Keep overlays and automatic compilation disabled, an
independent empty cache, and the existing strict backend/code checks. The
hash-bound title helper retains its explicit existing interpreter interval;
this is not a claim that all execution is ordinary host code.

`run_tests.sh` runs synthetic packet-contract/source/model/cleanup/owner/real-bridge-stub tests
at O0 and O2, plus preparer regression tests. `SANITIZE=1` adds ASan/UBSan;
this executor requires `ASAN_OPTIONS=detect_leaks=0`. The optional source test
can read the exact private ROM/BOOT for pure decoding and recalculation; it
executes no game code and changes neither input.

No original ROM/save/generated source changes, new runtime observation,
GitHub publication or new license grant is part of this implementation.

## Publication-flags correction after native run002

The original result bit0 is copied from the selected weapon type. Both
selected saber records derive prepared low2=1, hence exact prepublication
flags `{1,1}`. The initial implementation incorrectly retained the old spray
pair's `{1,0}` and its synthetic fixture repeated the error. Native run002's
existing `publish reason=flags` therefore rejected safely; its audit proved
admission only. No missing live flag value is inferred from the error.

This correction checks the source type and prepared low2, demands result
flags exactly1 at both publication hooks, and retains context bit0=1 in both
generated packets and original commit-result observations. SFC role flags
remain `{0100,0}`; descriptor flags remain owned by their original builders.
The dedicated pure contract accepts only the first full-HP, nonlethal saber
pair and rejects the prior spray context. The shared spray/lethal contract
and its recorded native validations are unchanged.

See [`publication-flags-audit.md`](publication-flags-audit.md) for the pinned
static writer chain and validation boundary. Historical v1 pure results are
retained in `validation-v1.json`; they did not prove the native publication
contract. `validation.json` describes the corrected source and current tests.

## First native acceptance

The v2 fixed profile completed normal menu selection of beam saber, one owned exchange, its causal original cleanup, the next normal counter prompt and exit0 on x86-64. The two earlier refused runs are preserved in native-validation.json. Weapon UI values remain original PS1, and this does not establish other actors, later turns or ARM behavior.
