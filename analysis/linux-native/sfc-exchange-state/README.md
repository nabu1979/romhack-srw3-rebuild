# Pure SFC exchange state owner

2026-10-18. Self-authored C++17 component; no runtime attachment, guest-memory writes, file I/O, seed selection, policy selection or game execution.

## Scope and fixed domain

This owner accepts **exactly two already prepared ordinary SFC resolution packets**, in direction order 0 then 1. The caller must establish the explicitly named `external_prepared_two_normal_nonlethal_v1` domain before admission. Each packet contains the existing resolution kernel's `Input` and `Result`.

Nonlethality is a caller precondition: this component does not receive final damage or HP and cannot prove it. It does not decide whether a counterattack happens. There is no omitted packet, cancel-counter packet, lethal cancellation, defend/evade policy, linked exchange or inferred fallback. `PacketKind` 2 and every unknown kind are rejected. Both accepted packets are replay-checked by the existing kernel; no formula is duplicated.

The new [owned packet bridge](../sfc-owned-packet/sfc_owned_packet.hpp) can be a later producer/consumer, but is not linked here. This owner stores neither final damage nor PS1 result flags. A later complete runtime exchange packet needs an explicit schema extension or a proven staged-RAM derivation contract for those additional fields. Do not call this a complete game-result transaction.

## API and lifecycle

Header: `sfc_exchange_state.hpp`.

- `initialize`: requires an explicit RNG and nonzero source/rules/mapping identities. A default `State` is canonically absent, not a zero-seed campaign. Reinitializing a ready owner is refused.
- `admit`: validates the owner, exact next ticket and exchange identity, then verifies both externally supplied packets in sequence against a local RNG copy. Stores before/after states and packets. The official RNG remains unchanged.
- `publish(..., 0, out)`: returns packet 0 and commits the complete two-packet after-RNG exactly once.
- `publish(..., 1, out)`: returns packet 1; the official RNG remains at that same after-state.
- `finish`: only after both publications; clears transaction data while retaining RNG, binding and last ticket.
- `abort`: only after admission and before any publication; clears transaction data, preserves the original RNG, and consumes the admission ticket. It is not authorization to fall back to another gameplay implementation.

Phases are `idle → admitted → published_0 → published_1 → idle`. The first transition back to idle is `finish`; `admitted → idle` is the only abort edge. Reentry, skipped direction, duplicate delivery, early finish, abort after publication, unknown profile/kind, missing identity, invalid state and ticket overflow are refused.

Every rejected operation leaves all destination object bytes unchanged. Successful publication also rejects an output `Packet` that aliases any part of the owner, preventing an output assignment from corrupting a stored sibling packet. Structural equality compares actual fields and optional-value presence, never native struct padding.

Validation replay uses copies and performs bounded arithmetic. It does not consume additional authoritative RNG draws. There are no allocations, callbacks or external effects in the owner implementation. Calls must be serialized by the caller; failure atomicity here is not cross-thread atomicity.

### Identity and stale callers

The immutable owner binding is three caller-supplied 32-byte identities: source, rules and mapping. An exchange additionally binds:

- Monotonic 64-bit admission ticket, including aborted admissions
- Nonzero aligned entry SP and caller RA
- Both opaque action keys
- Nonzero 32-byte raw-snapshot identity

These are equality guards, not proof that live game memory matches them. Action keys are not interpreted as counter policy. The owner does not calculate or authenticate the digests. A valid digest need not be a secret, and no cryptographic authentication is provided.

At every actual callback, the runtime must derive/verify the expected identity from its current context. Do not reuse a cached identity as proof that a callback belongs to this exchange. Clear host-side cached tokens after every reset or restore. Tickets can repeat across a deliberately restored timeline; their numeric value alone cannot distinguish a stale host continuation from a valid restored one.

## Guest publication is still the caller's transaction

`publish` changes only its own state and returns a value. It does not atomically write guest result records or call the PS1 continuation. A caller can prepare a prospective next-owner copy and output packet, validate all guest writes, then commit guest data and owner together inside an exclusion scope where no event pump, callback, snapshot or restore can observe a partial commit. Any possible failure during guest publication needs its own rollback/commit design.

Because publish 0 commits the RNG after **both** directions, a snapshot at `published_0` must include the second cached packet, both RNG endpoints and the phase. Saving the ring alone loses the pending publication. The existing kernel's one- or two-draw behavior is preserved for each packet; the owner does not defer or suppress the second packet's draws based on later lethal/counter decisions.

## Snapshot safety and restore behavior

`snapshot_safe` is deliberately conservative:

- State must pass semantic validation
- Caller must attest that guest state is materialized
- No native host context may be active
- No external guest publication may be in flight
- Every active phase additionally needs a caller-verified continuation contract

The function cannot inspect a CPU, stack, guest RAM or scheduler. Setting a boolean does not prove such a contract. This library makes no same-PC canonicality claim.

`decode` supports every phase for semantic round-trips, staged inspection and future integration. It does not itself authorize replacing a live owner.

`decode_compatible`, the compatibility-only restore decoder, requires an initialized incoming state, exact source/rules/mapping binding and **idle incoming phase only**. It refuses all active phases with `active_restore_unsupported`, leaving the destination untouched. Active incoming restore stays closed until a complete CPU/RAM/packet continuation contract is established. An absent boot fixture can be decoded, but cannot pass this initialized restore helper.

This helper **does not inspect the destination's current phase, callbacks, native host context or an external commit already in flight**. It does not call `snapshot_safe` automatically. An idle incoming blob could otherwise replace a currently active owner. The runtime must independently establish a safe load boundary, stage and validate the CPU/RAM/owner bundle, apply the bundle together, and discard stale host tokens before resuming. Incoming idle-phase compatibility alone is not a guarantee that live restoration is safe.

Ordinary campaign slot/suspend loading must not call this codec to rewind the ring. The reviewed SFC loaders retain the current boot stream; [whole-savestate persistence and ordinary-save semantics](../sfc-state-persistence/README.md) are separate.

## Portable format v1

The wire is exactly **896 bytes**, little-endian. Native bools, enums, padding, optional objects and pointers are never copied.

| Offset | Bytes | Contents |
| --- | ---: | --- |
| 0 | 8 | `SRW3EXC` followed by zero |
| 8 | 2 | Version 1 |
| 10 | 2 | Header size 32 |
| 12 | 4 | Total size 896 |
| 16 | 4 | Owner profile |
| 20 | 4 | Initialization state |
| 24 | 4 | Phase |
| 28 | 4 | Reserved zero |
| 32 | 8 | Last admission ticket |
| 40 | 96 | Source, rules, mapping identities |
| 136 | 160 | Official RNG, using existing RNG wire codec |
| 296 | 56 | Exchange ticket, SP, RA, action keys, snapshot identity |
| 352 | 160 | Transaction before-RNG |
| 512 | 160 | Transaction after-RNG |
| 672 | 112 | Packet 0 |
| 784 | 112 | Packet 1 |

Each packet is kind (4 bytes), 13 explicitly encoded input u32 fields (52 bytes), then the result (56 bytes). The result stores origin tags; a five-bit boolean mask; draw count, before/after pointer, hit word and remainder; a five-bit optional-presence mask; and five u32 optional slots. Absent optional slots must contain zero. Hit/raw-critical words are range-checked before narrowing to u16. All other result fields and optional shapes must exactly match kernel replay.

Absent/idle transaction storage must be canonical, including empty packets and zero semantic RNG objects. Those absent RNG objects still use the nested codec's valid envelope; they are not initialized gameplay seeds.

Decoding checks exact size before any payload reads, validates magic/version/header/total/reserved bytes, validates every nested RNG envelope, checks enums and transaction invariants, and replays the pair to verify its results/after-RNG. A staged local object is published only on complete success. Encoding validates the entire owner before publishing any bytes.

This is a semantic codec, not an authenticated container. An attacker can create a different internally consistent state, and changes to identity bytes can still be structurally valid. The surrounding container must handle integrity, expected identity, durable storage and staged CPU/RAM relationships. Unknown format versions and owner profiles are refused; future final-packet fields require deliberate versioning.

## Verification

`sh run_tests.sh` builds and runs native O0, O2 and ASan+UBSan configurations with strict warnings. LeakSanitizer is disabled for the execution environment's ptrace limitation. No game is run.

Each final configuration passes **44,063 checks**. Debian GCC 14.2.0-19cross1 O2 under QEMU user 10.0.13 also passes the same checks. All four configurations produce synthetic wire fingerprint `4d58a6d8e9597a9f`. This fingerprint compares the tested byte streams across builds; it is not a file-integrity or authentication feature.

Coverage includes:

- All 64 even RNG pointers and miss, ordinary-hit/critical, heat, threshold-256 and raw-flag-halved branches
- Full phase lifecycle, abort, duplicate/out-of-order calls, ticket reuse/overflow, identity changes and aliased output
- Every phase round-trip with canonical re-encoding; explicit all-zero RNG and absent-state behavior
- All shorter lengths backed by genuinely short buffers, null/overlong and unaligned inputs
- Header/reserved/nested-RNG/result corruption and every one-bit change of a valid active 896-byte wire: rejection must preserve output bytes; acceptance must remain semantically valid and canonical
- Exact little-endian field checks and whole-owner rejection atomicity
- Snapshot exclusion conditions, binding mismatch and refusal of all active live restores

The tests do not establish nonlethality, game-memory identity, runtime commit correctness, PST/rewind attachment, ordinary-save durability, actual counter policy, handheld behavior or the safety of a live active-phase continuation. No runtime or GitHub files were changed. A parent-coordinated read-only review found no mandatory code changes; its load-boundary clarification is incorporated above.
