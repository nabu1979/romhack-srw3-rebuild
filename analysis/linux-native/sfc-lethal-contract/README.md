# Pure fixed-pair lethal exchange contract

This independent, authored value component supports the next **fixed**
Dra-C/soldier → GM/Hayato normal attack/counter trial. It is not connected to a
runtime, guest memory, owner, bridge or source splice. Existing nonlethal
profiles and their tests are unchanged. No game data or generated game code is
included here, and no new license grant is made by these files.

The governing static evidence and future integration plan are in
[`../lethal-exchange-design/README.md`](../lethal-exchange-design/README.md).

## Established behavior

- Prepare both directions in order from the same explicit pre-RNG, even when
  the first packet is lethal. Packet 1 still targets side 0's original HP.
- Preserve every generated resolution/arithmetic/flag field and the complete
  after-RNG. Both packets are mandatory. This component neither consumes a
  live RNG nor chooses a seed.
- Derive separate normalized **result** flags: after first kill, clear only
  packet 1's result kill bit `8`. Retain its hit, critical, context and computed
  damage. Do not write these result flags into descriptor flags.
- Project the original commit endpoints. First kill gives `(H0, 0)`;
  otherwise `(H0-D1, H1-D0)`, with inherited capped damage. Two computed kills
  still give only the first applied kill.
- Outgoing-attack mask `1` after first kill means reverse damage and the acting
  selected-ammo path are suppressed. The reverse actor's common tail, including
  its original resource handling, still runs. Mask `3` includes attempted misses.

Damage, minimum-one hit behavior, critical rules, hit tests and RNG stepping
are delegated to the existing `sfc-owned-packet`, `sfc-resolution-kernel` and
`sfc-core` implementations. This file does not introduce a second formula.

## Admission and trust boundary

The only accepted profile is
`fixed_pair_two_normal_unlinked_current_hp_v1`, with the explicit
`caller_verified_fixed_pair` declaration. The caller must establish the pinned
live identities, source-derived stats and unchanged maximum HP, selected
weapons, normal/manual actions, terrain, resources, mapping and frame. No
arbitrary-actor or automatic battle-selection support is provided.

The profile's numeric enum value is local to this namespace. It is **not** the
old exchange owner's profile or a wire-format authorization. A future owner
needs a separately versioned profile/binding; do not reinterpret its existing
`external_prepared_two_normal_nonlethal_v1` as lethal-capable.

Pure checks performed here:

- Both `1 <= current_hp <= maximum_hp <= 65535`; both packet target HP values
  exactly match the opposing admitted current HP.
- Map flags and linked target are validated at full supplied width before
  interpreting them as bytes. Reject map flag `4` for either participant and
  require both linked targets to be `0xFF`.
- Direction contexts are exactly `1/0`. Attacker raw role flags are exactly
  `0x0100/0`, matching the existing fixed trial. Status, defender flags and
  unsupported effects are zero. The first role's critical-delta halving stays
  enabled; it is not heat or a newly supported special attack.
- Reaction/limit values are paired consistently in the reverse direction.
  The inherited kernel validates every scalar field, even on a miss.
- Heat and the threshold256 shortcut are outside this profile. With the
  accepted role flags, a direction 0 delta255 becomes threshold128 and still
  consumes a critical draw; direction 1 threshold256 is rejected.

Other map bits are retained, not newly interpreted or approved. The adapter
must retain the existing fixed-profile guards for those bits. Numeric fields
are explicit so tests can use artificial numbers; declaration alone never
proves that arbitrary numerics belong to the live fixed pair.

`prepare` constructs a local candidate and publishes it only on full success.
An invalid second packet therefore changes neither the destination contract
nor an independently supplied input/RNG. It never narrows invalid external
values or silently falls back to neutral behavior.

`validate` recomputes from the contract's own input/pre-RNG and structurally
compares every generated and derived field, including optional-field presence.
This proves **consistency, not admission authenticity**: a coherently replaced
input, or a changed maximum HP that leaves the calculation unchanged, can
still replay. Before using the observation helpers, call `validate_against`
with independently retained trusted input and pre-RNG, and enforce the owner's
source/rules/ticket/frame/stage checks. Do not pass the potentially modified
contract's own fields as a substitute for trusted retained values.

No native-layout `memcmp` is used for semantic equality. The tests only copy
object representations to prove a rejecting call did not write its output.

## Observation helpers

- `check_result_records`: normalized result flags and durable result `+2`
  damage must exactly match. Even a suppressed reverse attack retains its
  generated damage record. Stale high bits are rejected, not masked away.
- `check_actor_hp`: choose admitted current HP for commit entry, or projected
  final raw HP for commit finish. Unknown boundary values fail closed.
- `check_initial_descriptor_hp`: before animation, descriptor `+0E` matches
  admitted current HP and `+10` matches unchanged maximum HP. It checks no
  descriptor flag and must not be used as a post-animation HP assertion.

These helpers self-replay but are stateless. They cannot make duplicate
commit entry/finish safe, authenticate a live frame, finish an owner ticket,
or detect a stale RAM pointer. They impose no result `+4 == 0` assertion and
no whole-row equality across the original death helper. Only original game
code remains responsible for HP/ammo/EN, death bookkeeping and map cleanup.

## Pure tests

Run `sh public/sfc-lethal-contract/run_tests.sh` from the repository root.
It compiles at `-O0` and `-O2` using the existing compiler. The optional command
`ASAN_OPTIONS=detect_leaks=0 SANITIZE=1 sh public/sfc-lethal-contract/run_tests.sh`
also checks AddressSanitizer/UndefinedBehaviorSanitizer. LeakSanitizer cannot
run under this execution environment's ptrace; leak checking is explicitly
disabled for that command, not counted as passed.

Coverage includes all 64 RNG start pointers; both miss/hit/critical choices;
HP immediately below/equal/above damage thresholds; first/counter/both-computed
kills; RNG equality across HP changes; reversed packet HP; both-side invalid
widths/flags/link/current/max HP; invalid second-packet failure atomicity;
every generated resolution/arithmetic field, option presence and derived
projection; all 64 after-RNG words and trusted pre-RNG words; stale result
flags; current/max descriptor separation; zero-core minimum damage; upper
damage cap; role-flag halving and extreme threshold128; and coherent input/RNG
replacement rejected by independent admission binding.

These are pure code tests, not evidence of a lethal game animation, original
death cleanup, map return, or ordinary-operation reachability. No game/CPU/
emulator run, ROM/save write, runtime observer or generated-source change is
performed by this directory.
