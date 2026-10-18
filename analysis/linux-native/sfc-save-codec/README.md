# SFC whole-machine title-section codec

2026-10-18. Personal C++17 prototype. This directory makes no new MIT or other
license grant. Existing dependencies retain their existing notices unchanged.

## Result and boundary

A **624-byte, little-endian, allocation-free** title-state section now encodes
and fully validates the current SFC RNG plus idle/terminal ownership state.
It accepts the existing external-prepared owner and the two existing fixed
native encounter-model policies, without merging their identities or counters.

This is **not a connected save/load feature**. There is no file I/O, game run,
ordinary-save change, boot-state patch, live restore, boot-seed selection,
entropy source or checkpoint schedule here. All tests use synthetic data.
No original save, SRAM, card, game image or runtime source is written.

- An external-prepared owner must be initialized and idle.
- A native model must be idle or terminal, with all transient transaction fields
  cleared exactly as `trial_model.cpp::complete_cleanup` clears them.
- Every intermediate phase, including admitted, partially published, committing
  and awaiting-cleanup, is rejected. No cached packet is treated as a resumable
  native stack frame.
- The post-enemy-death policy retains its entire still-needed retirement
  receipt. Omitting that receipt would lose the later one-use reference
  permission and its actor-removal identity checks.
- `decode` requires an independent expected profile and exact nonzero source,
  rules, mapping and implementation identities. Native profiles additionally
  require a cleanup-trace identity. External-prepared requires that unused
  cleanup identity to be zero.
- `stage_native` and `stage_external` return detached, normalized value objects.
  Successful staging does **not** mean that a game can resume safely from them.
  No API commits the result into a live runtime.

The title section belongs only in a future whole-machine snapshot/rewind
bundle. The reviewed SFC ordinary slot and suspend loaders retain the current
boot RNG stream. Do not call this codec on slot selection, ordinary card load,
card import/rebind, or ordinary save. See the bounded
[save lifecycle review](../sfc-seed-contract/save-lifecycle.md) and the existing
[whole-machine integration plan](../sfc-state-persistence/README.md).

Next-boot seed metadata is deliberately absent. It is a separate product
lifecycle and must not be inferred from a ring snapshot or slot ID.

## Interfaces and atomicity

`validate` checks a semantic value without touching it. `encode` validates the
entire value, builds a local byte array and assigns its output only on success.
`decode` checks the exact size before any data read, frames every section,
validates every payload and identity, then publishes one local value. Each
rejecting operation leaves all destination object bytes unchanged.

No `memcpy` of native objects, `sizeof(struct)` wire calculation, pointer,
container capacity, enum storage layout, bool storage or optional storage is
serialized. Integers use explicit byte shifts; narrow RNG words are decoded
only through the existing validated [RNG codec](../sfc-rng-wire/README.md).
An all-zero initialized ring remains valid. It is never silently seeded or
replaced. The codec draws no RNG words.

`capture_external` and `capture_native` are projections, not automatic runtime
snapshot callbacks. Both require explicit boundary attestations:

- guest state has been materialized;
- no native host call, guest publication, cleanup operation or restore is in
  flight.

Defaults refuse capture. The caller, not these booleans, must establish those
facts using the actual emulation-thread exclusion scopes. `capture_native`
receives the model and persistent retirement receipt, not the whole runtime
adapter; it cannot inspect the adapter's cleanup or commit guard itself.

The decoder's `Expected` must come from fixed activation-time configuration.
Do not derive it from the incoming bytes. The implementation identity must be
changed whenever the profile's omitted-cache rules, continuation assumptions,
schema or ownership semantics change. This codec does not calculate a trusted
build identity or authenticate any hash. A nonzero digest is merely a value;
matching expected digests prevents accidental compatibility mismatches, not
malicious alteration. Outer integrity/authentication is separate.

No state object is thread-safe. Logical rejection atomicity is not atomic
publication of CPU, RAM and owner across threads, nor crash-safe storage.

## Format v1

Exactly 624 bytes. All multi-byte integers are unsigned little-endian. Every
reserved byte must be zero. There are no optional/ignorable sections in v1;
unknown sections, duplicate sections, missing sections, unknown per-section
schemas and noncanonical ordering are all rejected.

Header (32 bytes):

| Offset | Width | Value |
| --- | ---: | --- |
| 0 | 8 | ASCII `SRW3SAV` plus NUL |
| 8 | 2 | Wire schema 1 |
| 10 | 2 | Header size 32 |
| 12 | 4 | Total size 624 |
| 16 | 4 | Local title ID 3, meaning this SRW3 codec |
| 20 | 4 | Exact profile ID |
| 24 | 2 | Required section count 4 |
| 26 | 2 | Initialization 1 (ready only) |
| 28 | 4 | Reserved zero |

Profiles: 1 = external-prepared idle; 2 = fixed native mixed-reference model;
3 = fixed native post-enemy one-reference model. Zero and unknown values are
rejected. These are codec-local IDs, not PS1 title IDs or existing enum ABI.

Each section has a 16-byte header: tag u32, schema u16=1, header-size u16=16,
payload-length u32, flags/reserved u32=0. Tags appear exactly in order 1,2,3,4.
Length arithmetic checks remaining size before access and cannot wrap on an
untrusted length.

| Header | Payload | Tag | Payload size | Contents |
| ---: | ---: | ---: | ---: | --- |
| 32 | 48 | 1 | 160 | Five 32-byte identities: source, rules, mapping, cleanup trace, implementation |
| 208 | 224 | 2 | 160 | Existing version-1 `SRW3RNG` envelope and ring |
| 384 | 400 | 3 | 48 | Owner phase, terminal, tickets, counts and flags |
| 448 | 464 | 4 | 160 | Persistent retirement receipt, or canonical all-zero absence |

Owner payload:

| Relative offset | Width | Contents |
| ---: | ---: | --- |
| 0 | 4 | Phase: idle=1 or terminal=2 only |
| 4 | 4 | Terminal: none=0, two-owned-complete=1, owned-death=2, fixed-actor-lost-in-reference=3 |
| 8 | 8 | External-prepared last ticket; zero for native profiles |
| 16 | 8 | Native last epoch; zero for external profile |
| 24 | 8 | Native last owned ticket; zero for external profile |
| 32 | 4 | Native completed owned count, 0..2 |
| 36 | 4 | Bit 0 reference seen; bit 1 reference touched fixed actor; bit 2 post-death reference completed; bit 3 owned enemy retired |
| 40 | 8 | Reserved zero |

The native last owned ticket equals the completed-owned count at these safe
boundaries, because the reviewed model has no owned-abort edge. Last epoch is
at least that count. A strictly greater epoch means at least one reference
encounter occurred. Terminal and phase combinations, count limits and all four
history flags are cross-checked. Owned death requires two completed owned
encounters: the reviewed first-owned admission proves a nonlethal upper bound. An exhausted 64-bit epoch/ticket is retained
without wrapping; the existing next-admission checks still reject overflow.

Retirement payload:

| Relative offset | Width | Contents |
| ---: | ---: | --- |
| 0 | 4 | Presence, exactly 0 or 1 |
| 4 | 4 | Battle evidence bits: occupied rows=1, ordinary dispatch=2 |
| 8 | 8 | Retired owned encounter epoch |
| 16 | 8 | Retired owned encounter ticket |
| 24 | 4 | Token route; present receipts require owned=1 |
| 28 | 4 | Token post-death-reference flag; present receipts require 0 |
| 32 | 32 | Two actor keys, each slot/row/robot/pilot as four u32 values |
| 64 | 4 | Entry SP guest virtual address |
| 68 | 4 | Caller RA guest virtual address |
| 72 | 32 | Raw battle identity digest |
| 104 | 32 | Admitted snapshot digest |
| 136 | 12 | Three guest root addresses |
| 148 | 12 | Removed enemy's guest unit/robot/pilot addresses |

These addresses are checked, bounded guest-relative values, never host
pointers. Actor keys must classify as the exact fixed owned pair; the original
ordinary caller, aligned stack range, nonzero digests, root ranges and actor
address derivations are checked. Receipt epoch must equal the current epoch
before the one reference, or be exactly one less after it. Receipt binding
and after-RNG are not redundantly serialized: capture requires exact equality
to the owner, and staging reconstructs both from those validated shared values.
The native reference path leaves the SFC RNG unchanged.

A receipt exists exactly when the post-enemy profile has retired its owned
enemy. The mixed policy may remember that an enemy died without retaining a
receipt, because it has no later reference admission. Every unused receipt
field must be zero, including token arrays, addresses and digests.

The pure encounter model also has an allied-death terminal. The codec can
represent that detached terminal value; the current live runtime adapter
rejects allied first-kill admission. Encoding a model terminal does not expand
the live gameplay domain or establish its cleanup/resume behavior.

A later source-only [limited checkpoint connection design](runtime-integration-plan.md)
separates essential SFC integration work from existing general loader defects.
It proposes a narrowly checked post-cleanup boundary and keeps the current
runtime blocks intact; no connection or game test was performed.

## Planned boot_state connection, not implemented

The existing `sfc-state-persistence` plan remains the outer integration
contract. This directory reserves no PSX section tag and changes no PST
version. The future implementation must:

1. Register a fixed title-state provider at activation. Pin the expected
   profile, identities and compatibility gate before checking snapshots.
2. Capture RAM, CPU and this title section at one verified safe emulation-thread
   boundary. Check the **live** runtime model, cleanup guard and commit flag,
   plus existing host-call/callback/scheduler exclusion scopes. The fact that
   `complete_cleanup` sets model idle/terminal inside a callback is insufficient;
   the callback still has to return.
3. Reject duplicate or missing outer title sections as well as malformed inner
   data. Gate old readers explicitly with coordinated PST/build compatibility;
   the current outer reader's unknown-tag skipping is not safe for indispensable
   SFC state. Never bypass existing BIOS/codegen/layout checks.
4. Decode every section and stage detached owner values in pass 1, before CPU or
   RAM mutation. Validate receipt roots/actors/removal state against **staged**
   RAM, not the pre-load live RAM. Verify source/profile and dispatchable PC,
   all applicable CPU/RAM relationships and safe load boundaries for every load
   caller, including rewind/raw-buffer callers.
5. Preallocate anything needed before pass 2. Commit CPU/RAM/title together
   without allocations, I/O, callbacks, RNG initialization or guest continuation.
   Clear stale bridge/adapter tokens and derived caches only at that commit.
6. Keep the current experimental runtime snapshot/rewind blocks until this
   connection and its tests exist. The codec does not remove either block.

At reviewed idle/terminal boundaries `runtime_owner.cpp` keeps old `raw`,
`raw_seal`, `selected_ws` and inactive `commit` payload bytes. They are not
continuation state: a new admission replaces raw/selection data and resets
commit/cleanup before use. `stage_native` intentionally returns only the
model and retirement receipt. A future runtime adapter may form a fresh
`runtime_owner::State` with those two members and zero other cache members,
**only after** auditing that rule against its pinned implementation and
validating the staged machine. This directory neither performs that assignment
nor certifies the bridge's `ready`, `busy`, source/boot cache or global snapshot
block lifecycle. Updating source must not silently reuse this compatibility
assumption.

Whole-machine restoration still does not undo memcard writes already flushed
to external files. That external side effect is separate from title-state
rejection atomicity and ordinary-save semantics.

## Verification

Run `sh run_tests.sh` from this directory. O0, O2 and ASan+UBSan each pass
**51,600 checks** and produce synthetic wire fingerprint
`622c2266d6ad41fe`. The fingerprint compares tested byte streams; it is not
integrity or authentication. The final source and test additionally compile
with `-Wconversion -Wsign-conversion -Werror`. LeakSanitizer is disabled for the
execution environment; AddressSanitizer and UndefinedBehaviorSanitizer remain
enabled with halt-on-error.

Coverage:

- All 64 even RNG pointers; all-zero and nonzero rings; each profile; idle and
  terminal shapes; overflow/exhausted counter preservation
- Native model cleanup to safe idle, decode/stage, and equivalent subsequent
  reference lifecycle; terminal one-use reference permission retained and
  consumed exactly once in detached model tests
- Canonical receipt identity and address checks; absent receipt rejection;
  all active capture phases refused; stale transient fields refused
- Every shorter input length with genuinely short allocations; null, overlong,
  huge declared sizes and unaligned input
- Schema/title/profile/initialization/identity mismatches; reserved flags;
  missing/duplicate/unknown/reordered sections; malformed lengths; nested RNG
  envelopes; receipt enum/presence/counter/actor/address corruption
- Every one-bit mutation of a valid full receipt state and 10,000 deterministic
  multi-byte mutations: rejection leaves output bytes unchanged; accepted
  mutations must validate and re-encode canonically
- Independent virtual big-endian host byte storage builds the complete expected
  wire, decodes its LE scalar fields, and matches production bytes, including
  non-palindromic u16, u32 and u64 values. This is an emulated representation
  test, **not** execution on real big-endian hardware.

Retirement fixtures are synthetic; this suite does not run the causal
`cleanup::retain_removed_enemy` producer against staged RAM. The existing
producer tests remain separate. A read-only independent review found the
first-owned-nonlethality invariant must also constrain death terminals; that
check and coordinated malformed-wire/state regressions are included above.

No native runtime save/load, PST round-trip, rewind, crash durability, staged
RAM retirement verification, active continuation, cross-build migration,
handheld behavior or ordinary-card integration was tested. Those remain
explicitly outside the delivered codec.
