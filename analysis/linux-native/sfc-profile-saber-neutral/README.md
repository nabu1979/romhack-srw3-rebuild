# Source-authenticated GM saber endpoint for the neutral host

This is a new private authored component, with no new license grant. Existing
third-party notices remain in the unchanged dependencies. It wraps the frozen
`sfc-profile-gm-saber-adapter` and the frozen GM saber source, reader, model,
packet contract and causal cleanup. It does not link the old saber bridge or
construct another authoritative Lifetime. It performs no file reads, guest
writes, logging, seed generation, game execution, native installation or card
I/O. The enclosing neutral host owns its one v2 Lifetime and serializes calls.

## Fixed profile and source setup

Only the frozen first ordered Dra-C/soldier to GM/Hayato encounter, with manual
GM beam-saber selection and both possible criticals nonlethal, is supported.
The actor/weapon/table/mount, full HP800/900, morale100, EN91/80, space/distance1,
neutral/no-parts/no-upgrade, prepared values and original commit guards remain
unchanged. No reference/no-draw battle, spray, second encounter, loaded-progress
requalification or automatic response selection is introduced.

At true boot, before the enclosing Lifetime is initialized, call
`Endpoint::prepare_source(rom, boot)`. It can succeed only once and calls the
actual frozen `saber_source::verify`. That verifier checks both complete input
sizes and SHA-256 values before decoding, then checks exact selected records,
names, mount lists, tables and source arithmetic. There is no public API that
accepts a hand-built Source, a caller-supplied digest, an authenticator callback,
a ring or a seed. The endpoint retains the authenticated BOOT and constructs
exactly the frozen saber bridge's source/rules/mapping/cleanup Binding. Rejected
setup preserves the endpoint and Lifetime.

`verify_static` retains every static code/data span and copied title-scope code
comparison from the frozen saber bridge. All memory-dependent methods call it
again. `extra_native_ranges` and `extra_native_range_count` expose the unchanged
six additional native spans. The host must also retain the unchanged base
`sfc-owned-trial/backend_ranges.hpp` ranges, native-text checks, forced-interpreter
exclusion and CPU/store/backend restrictions. Static byte equality by itself is
not proof of the current native callsite or backend mode.

## Initial-epoch capability is not a restore receipt

After the host initializes its sole Lifetime with the already-authenticated,
explicit fixed test ring, `arm_initial_epoch` may issue one opaque
`InitialEpochCapability`. It requires idle, boot generation1, progress generation1,
encounter epoch0, operation serial0, publication count0 and completed count0. The
capability binds this endpoint and its authenticated source and exact initial
Lifetime generations. It does not contain or initialize RNG state.

This capability establishes only the initial source/epoch boundary. It is not
an accepted-blob receipt, a request/apply/final-commit proof, a stationary rifle
fixture receipt or evidence that the live saber selection is eligible. No
accepted-blob receipt contract exists in the frozen saber adapter/source API.
The enclosing neutral host must independently authenticate its specifically
approved initial blob and prove the real restore lifecycle with a separate,
typed saber receipt before calling `admit`. That host receipt is deliberately
outside this endpoint. The endpoint neither fabricates nor consumes a rifle
receipt. Successful native restoration is not claimed by this component.

`admit(memory, registers, capability)` checks the capability and static bytes,
then runs the frozen adapter's complete live admission before consuming the
capability. Rejected admission leaves all state untouched. A foreign, empty,
reissued, stale or consumed capability rejects. Even an intervening completed
Save or cancelled card operation changes the serial, so a pre-card capability
cannot requalify. `invalidate_progress` requires the card lease and permanently
consumes even an unused capability while preserving authenticated source and the
Lifetime's ring. No card result can rearm this initial-only endpoint.

## Publication and completion

The endpoint delegates E0/B0/P0 and E1/B1/P1 without changing the frozen adapter.
P0 accepts the pair's prospective after-ring into the one Lifetime exactly once.
P1 uses the cached second packet and never publishes or draws again. The opaque
pending object binds adapter identity, battle ticket, local token, snapshot seal,
direction and barrier phase. Default, foreign, duplicate and old-phase pending
objects reject without mutation.

The host remains responsible for the actual publication protocol:

1. Under callback exclusion, validate backend/current boundary and prepare.
2. Execute the original store-cycle barrier, repeat backend/current-boundary
   validation, discard the earlier proposal and prepare a fresh pending object.
3. Keep exclusion across pending validation, original halfword flag store and
   readback, GPR18 damage transfer and pending acceptance. Keep selected context
   bit0=1 and the unchanged original subsequent result stores.
4. Treat any post-effect inconsistency as fatal with no fallback. A host-model
   rejection cannot undo a guest-side store.

`check_pending` and `accept_publication` do not themselves invoke a barrier,
inspect CPU/backend state or provide locking. The enclosing native wrapper
must provide those facts. This component exposes prospective values only and
contains no native writer.

Original commit entry/return alone cannot retire the Lifetime. Completion still
requires the frozen causal decoder chain: first post-commit decode, no-dead-enemy
removal scan, exact inner08 return/decode, exact outer08 return and final calling
opcode decode. Unrelated decodes in the legacy waiting phases do not produce a
receipt. Only the internally produced cleanup witness can retire the battle.
The endpoint is permanently consumed afterward. Parent hooks should leave
unrelated cleanup notifications original unless `waiting()` is true.

## Build and host-only verification

Build only `saber_endpoint.cpp` plus the frozen v2 session, saber adapter and
source/reader/model/cleanup/arithmetic translation units listed in
`dependency_pins.json`. Never link `sfc-gm-saber-trial/runtime_bridge.cpp`, the v1
Session, a v1-compiled adapter/object/library/PCH or a second owned bridge. The
new neutral host, native wrappers, source-preparation recipe and accepted-blob
receipt are separate components.

Run `sh run_tests.sh`. It verifies dependency hashes and complete local include
closure before and after compiling/running O0, O2 and ASan+UBSan host tests:

- `test_source_rejection.cpp` links the actual frozen source verifier and tests
  authored empty/wrong-size/zero/altered inputs. It reads no private inputs and
  does not establish successful real-source authentication.
- `test_endpoint_stub.cpp` is a separate executable with a deliberately named
  test-link replacement of `saber_source::verify`. Its authored buffers and the
  frozen synthetic fixture test boot-only setup, initial capability binding,
  rejection invariance, changed static bytes, full P0-only/P1-unchanged sequence,
  stale/foreign publication, original commit checks and causal cleanup. There is
  no production injection seam or build flag that weakens the real verifier.
- The unchanged frozen runtime-owner test is included byte-for-byte and retains
  its own main, rerunning all 13,156 baseline checks in the stub executable.

The stub sequence proves endpoint/adapter host behavior under its declared
synthetic authentication authority. It cannot prove true-boot placement, real
accepted-blob restoration, actual store-barrier behavior, native backend checks,
map return, a reusable encounter or real gameplay. No game target is built or
run by these tests. ASan leak detection is disabled consistently with the frozen
suites; address and undefined-behavior checks are enabled. Build products stay
inside ignored `.build/`. See `tests.log` and `validation.json` for actual results.
