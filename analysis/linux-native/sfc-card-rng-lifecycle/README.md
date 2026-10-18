# Ordinary-card RNG lifecycle candidate

2026-10-18. Independent private prototype. `runtime_connected == false`.
No existing runtime source, card, saved game, binary, snapshot block or rewind
block was changed. Tests use newly created synthetic files beneath `.build` and
read the already owned, pinned SFC image only for identity/table authentication.
No game execution, guest observer, dynamic guest logging or software download.
New files make no new license grant; existing dependency notices remain intact.

## Result and scope

This provides an executable Linux boot-seed reservation candidate, separate
from ordinary game cards. It removes the need for an external prepared RNG
fixture in a future product boot path. It does not connect or rearm either
existing experimental battle owner, implement unsupported encounters, or prove
a normal card save/load in the combined build.

- Authenticate the exact original SFC image, extract the three reset table
  slices, and execute the existing verified reset formula with 256 warmup draws.
- First use obtains a 16-bit word through Linux `getrandom`; existing valid
  metadata uses its next seed and never requests entropy.
- Reserve the next boot record durably before publishing one initialized
  `Session`. Repeated `start_boot_posix` on that session is rejected before I/O.
  Session is noncopyable and nonmovable; the caller must own one instance per
  runtime boot and serialize access on its emulation thread.
- Ordinary save/load/cancel/import/rebind/new-campaign checks have no mutation,
  I/O, entropy or RNG draws. Unsupported operation tags and non-idle owners are
  rejected. The check is a caller-side precondition, not proof of a guest menu
  boundary or a whole game-load transaction.
- The future exchange owner must borrow `Session::owned_rng()` as its single
  authoritative ring. Do not copy it into a second independently changing
  owner. This module has no two-battle or fixed-actor limit.

The earlier whole-machine codec/preflight work is preserved separately. Its
unfinished scheduler/device restore is no longer an added completion condition
for ordinary game saving; existing `.pst` and rewind blocks remain in force.

## Explicit restart policy, still a candidate

Policy `reserve_warmup_plus_one_v1`:

1. A valid existing record supplies `next_seed`; absence means explicit first
   use and obtains one platform word. Corrupt, unsupported or inaccessible
   metadata is an error, never an entropy fallback.
2. Run the reviewed SFC initializer exactly once from that seed and authenticated
   tables. Its 256th warmup word is `w`.
3. Prepare the next record with `next_seed = (w + 1) mod 65536` and reservation
   generation incremented by one. Generation overflow is rejected.
4. Persist that record, then expose this boot's initialized ring. In-game draws
   change the current ring only. There is no shutdown write and no periodic
   record update in this policy.
5. A later process boot consumes the reserved next seed, even if the previous
   process exited abnormally. It does not recover the previous running ring.

**Difference from original SFC:** the original seed word is advanced repeatedly
by a workload-dependent foreground loop after initialization. It is not a
once-per-VBlank counter. This candidate substitutes one explicit increment per
reserved boot, independent of elapsed time and combat draws. It preserves the
reviewed separation between running ring and next-boot seed, but does not claim
identical power-cycle seeds, hardware timing, entropy quality, statistical
independence or unique streams. A 16-bit seed necessarily permits repeats.
A crash after durable reservation but before gameplay can skip a reservation.

This policy must be adopted explicitly before runtime connection; it is not an
implicit new product default. The source-exact reset formula is independently
established; the next-boot cadence above is a new Linux product choice.

## Source and ordinary-card relationship

`../sfc-seed-contract/save-lifecycle.md` and its exact span hashes establish:

- SFC ordinary three-slot WRAM payload `$1000..12F4` (757 bytes), and larger
  suspend payload `$1000..1D05` (3334 bytes), omit ring `$1F00..1F7F` and pointer
  `$0083..0084`. Their SRAM payloads omit seed `$70:0030..0031` too.
- Reviewed successful load wrappers validate/copy progress without invoking
  the RNG initializer. A same-boot load retains the current ring at those
  boundaries. Later script execution is outside that bounded proof.
- SFC reset consumes the seed before SRAM signature validation may clear SRAM.
  An invalid signature does not establish a zero initial seed.

Those are SFC facts, not a claim that the PS1 progress byte layout is identical.
The existing PS1 ordinary route is guest SIO sector traffic into raw 128 KiB
`card1.mcd`/`card2.mcd`. No host RNG state is present in that route. This module
never receives a card pathname, slot number or payload and adds no card codec.

See `../sfc-card-rng-lifecycle-menu-review/README.md` for directly inspected
retained screens and exact controls. The proven baseline map-menu **セーブ**
creates a **コンティニュー** save; its retained numbered **ロード** list was
empty. Baseline x86 and ARM64 cold CONTINUE succeeded with copied cards and zero
savestates. SFC-owned/visual integration was absent from those baseline tests.

## 64-byte record, portable little-endian

| Offset | Bytes | Meaning |
| --- | ---: | --- |
| 0 | 8 | ASCII `SRWBOOT1` |
| 8 | 2 | Schema 1 |
| 10 | 2 | Total length 64 |
| 12 | 4 | Policy 1, `reserve_warmup_plus_one_v1` |
| 16 | 32 | Exact SFC image SHA-256, binary digest |
| 48 | 8 | Nonzero reservation generation |
| 56 | 2 | Next-boot seed |
| 58 | 2 | Reserved, zero |
| 60 | 4 | CRC-32/ISO-HDLC of bytes 0..59 |

No native struct serialization, pointer, current ring, per-slot value, battle
counter, trial actor, fixture identity, arbitrary executable hash or card digest.
CRC detects accidental corruption, not malicious tampering or provenance.
Unknown source/schema/policy, zero generation, nonzero reserved fields, CRC
mismatch, truncated and trailing input are rejected before output assignment.
The encoder validates wide seed input before narrowing. Zero seed is valid.

The fixed image identity is
`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`,
1,572,864 bytes. Table spans `[0x10000,0x10080)`, `[0x10100,0x10180)`,
`[0x10200,0x10280)` are byte-decoded only after whole-image verification.
No original table bytes or input-specific seeds are published here.

## POSIX prepare/persist/publish and failures

Caller supplies an already opened directory FD for a private, owned state
root. Use the existing durable saves root, outside the update overwrite set,
not an executable-version cache. No directory is created by this adapter.
Fixed files are `srw3-sfc-boot-v1.bin`, `.lock`, and `.pending` (all with the
same `srw3-sfc-boot-v1` prefix).

Order:

1. Reject a started session, unverified source or invalid directory.
2. Open dedicated regular single-link lock file with no symlink following,
   acquire a nonblocking exclusive advisory `flock`.
3. Read a regular single-link record through `openat(O_NOFOLLOW|O_NONBLOCK)`;
   only `ENOENT` means first use. Decode before creating a pending record.
4. Obtain first-use entropy if needed; prepare ring and encode the next record.
5. Create `.pending` using `O_EXCL|O_NOFOLLOW`, write all bytes with short-write
   and EINTR handling, `fsync` it, `renameat` to the record, then `fsync` directory.
6. Only now assign the live Session's ring/generation/started flag. No allocation,
   game callback, guest execution or RNG draw occurs in that publication.

All rejected calls leave the Session unchanged. Before successful rename the
previous record remains intact; a newly created pending file is removed on an
ordinary reported failure. Lock-file creation and temporary-file creation are
real filesystem side effects, so this is not a claim of total directory
immutability on error. A cleanup unlink failure can leave pending data and is
not represented as successful startup.

After rename, directory-sync failure returns **`durability_uncertain`**. The
replacement may already be visible/durable; the old record is not rolled back
and the Session is not started. A deliberate new boot attempt reads whichever
valid record is present and may skip an unused reservation. Never report this
error as successful startup or restore.

A crash before rename can leave `.pending`. It is preserved and subsequent
startup rejects it instead of truncating unknown data. Recovery tooling/UI and
power-loss testing are still absent. An operator must inspect/preserve that file
before a documented recovery; automatic guessing or silently generating a new
seed is not implemented. A missing sidecar under an accidentally changed root
cannot be distinguished from intentional first use; the launcher must keep the
state root stable and make migration explicit.

The advisory lock excludes cooperating boot reservations, not all gameplay or
card writers. Caller must separately prevent concurrent games/updates under one
state root. Untrusted mutation of directory entries during the operation is
outside the private-owned-directory contract. Actual removable-media/fsync
support and failure presentation remain runtime/platform acceptance conditions.

## Minimal future connection and remaining gameplay work

No shared runtime changes were made. Proposed sequence on the same pinned
source, within the already authorized Linux implementation/testing work:

1. Resolve the stable card/state root, authenticate the SFC source once, then
   reserve/init the Session **before guest execution**, not lazily at the first
   combat admission. Delete the fixture dependency only in a separate product
   adapter; preserve existing experimental fixtures and their labels.
2. Give a reusable product exchange owner this one ring. Separate per-exchange
   transaction phase from lifetime initialization. Existing combined stage 9
   and native two-owned/reference trial limits are test policies, not product
   rules. Removing their guards alone is unsafe; unsupported encounters need
   an explicit compatible implementation or an honest supported-scope boundary.
3. Preserve ring/pointer through every ordinary card operation. Before a
   progress-replacing load, ensure no live transaction can publish into changed
   guest progress. On successful load, reset or rebind game-progress-dependent
   caches/retired-actor records and invalidate stale transaction identities while
   retaining the Session/ring. A verified PS1 logical success boundary and a
   monotonic host generation are required; generic sector reads are insufficient.
   This module's read-only permit function does not implement those resets.
4. First qualify a route from a supported combat back to free map control.
   Current combined trials end at another enemy battle prompt; blindly sending
   the baseline save controls can hit intentional second-admission rejection.
5. Use copied ordinary cards to test map save/completion, same-process load with
   retained host RNG, and a new-process cold CONTINUE using this explicit boot
   policy. Check lifecycle counts/ordinary output only, with no new guest logger.

The current PS1 card flush opens the full image with `wb`, lacks fsync/atomic
replacement, and SIO Good does not check durable flush success. That existing
card durability issue is distinct from boot-record safety and from gameplay
menu reachability; this module does not claim to fix it.

## Verification

Run `sh run_tests.sh [/explicit/path/to/owned.sfc]`. The runner checks fixed
source dependencies, then uses O0, O2/NDEBUG and ASan+UBSan. It writes only this
directory's ignored `.build` synthetic test artifacts. Source verification is
static; no original instruction is executed.

Coverage includes full 65,536-word record domain; golden LE layout; virtual
big-endian scalar assembly and unaligned input; every wire bit corruption;
reserved/schema/policy/source/length rejection; nonzero generation/overflow;
output unchanged on reject; authenticated table extraction and reset wiring;
10,000 uninterrupted draws interleaved with all six card-operation checks;
boot-once behavior; current-stream retention and cold-start reserved-seed use;
first-use-only injected entropy; pre-phase failures at all eight storage steps;
post-rename uncertainty; stale pending files; locks and symlink targets;
unchanged synthetic 128 KiB card contents.

The test hooks inject failure **before** a phase. They do not exercise real
ENOSPC, partial kernel writes, EINTR, process crashes, power cuts, getrandom
failure behavior on a target device, or actual big-endian execution. Linux
getrandom is not called in tests: deterministic test entropy is injected.
Passing these independent tests is not a live SFC save/load completion claim.
