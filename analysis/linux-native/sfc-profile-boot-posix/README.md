# Durable POSIX boot-to-Lifetime candidate

Independent private prototype; no new license grant. No game/main hookup, actual
platform entropy call, user seed migration, ordinary card access or product
policy adoption is performed by the tests. Existing frozen modules remain intact. Existing dependency notices apply only
to their original files; they do not grant a license to these new sources.

## API and ownership

`profile_boot_posix::Runtime` owns exactly one new
`profile_session_production::Lifetime`, its directory FD and the successful boot
lock FD. Runtime and Lifetime are noncopy/nonmove. Profile/card adapters may
borrow `session()`; they cannot reset or replace its ring. Destroy adapters before
Runtime. All use is serialized on the emulation thread.

`start_once(directory_fd, authenticated_source, explicit_policy, hooks)` accepts
an existing directory FD only. There is no path default, source-file discovery,
card/slot identity, old-save inference, public PreparedBoot publication callback,
or temporary legacy Session. A started Runtime rejects before any I/O. The
production path uses null Hooks; tests always inject deterministic entropy.

The only accepted policy is the existing Linux candidate
`reserve_warmup_plus_one_v1`. It reuses the frozen 64-byte little-endian wire,
source identity, strict decoder and verified reset plus 256 warmup draws. First
use, proved only by ENOENT, draws one 16-bit word with Linux getrandom. A valid
existing record supplies its reserved seed without entropy. The new record
stores the next cold-boot reservation, not the running ring or current card slot.
Warmup-last-word plus one differs from the SFC's workload-dependent foreground
seed cadence. No missing SFC SRAM is inferred; power-cycle equivalence is not
claimed. The policy is explicit and still not a product default.

## Validation and publication order

- Reject started Runtime, unverified source and unknown policy before I/O.
- Duplicate the caller FD with close-on-exec. Require a directory owned by the
  effective UID with owner-only permissions; do not chmod or repair it.
- Open the existing dedicated boot-lock filename without following symlinks.
  Require an owner-only, owned, regular single-link file; acquire nonblocking
  exclusive flock. Successful Runtime retains this lock until destruction,
  unlike the frozen reservation-only helper. FD/path aliases of the same root
  contend on that lock. Older cooperating reservation clients also contend.
- Read the existing record without following symlinks, bounded to 65 bytes.
  Require the same file ownership/type/permission constraints. Decode exact
  schema/source/policy/length/reserved/CRC/generation. Preserve and stop on every
  non-ENOENT read or validation error; never generate a replacement seed.
- Check for any stale pending artifact before requesting entropy. Preserve and
  reject it, including symlinks/FIFOs/directories. Do not auto-recover it.
- Prepare the full ring and encoded next record locally. Create pending using
  O_EXCL, write fully with EINTR/short-write loops, fsync the file, rename over the
  validated record, then fsync the directory.
- After both fsyncs, transfer the two FDs and perform only noexcept fixed-size
  Lifetime assignment: ring, durable boot generation, initial progress, idle
  phase last. No allocation, callback or fallible validation occurs between
  durable reservation and live publication. Existing zero tickets/counts remain.

Failures leave Lifetime/ring/tickets unchanged. The Runtime remains unchanged
except that post-rename uncertainty sets a permanent `restart_required` flag.
A retry on that Runtime rejects before I/O/entropy, even with different inputs.
Before rename,
the old record is intact. The call may create the lock and its own pending file;
failed cleanup can leave pending, so the whole directory is not claimed unchanged.
Only this call's O_EXCL-created pending may be removed. Uncooperative writers in
the same private directory are outside the contract.

After rename, directory-fsync failure returns `durability_uncertain`; the new
record may already exist. Lifetime remains unstarted and Runtime is poisoned.
The native caller must stop
that startup, preserve the artifacts and report the uncertainty. There is no
rollback, retry or fallback in this module. A deliberate later startup may read
that replacement and skip one reservation. Tests model a separate cold lifetime
with a new Runtime,
not by pretending the failed attempt succeeded. A crash after durable reservation
but before guest start also skips a reservation safely.

The retained flock protects this boot root only against cooperating clients. It
is not a lock on arbitrary card paths or a guarantee for another program's card
writes. Explicit slot paths outside the root need their own deployment contract.
A moved/deleted record or accidentally changed root cannot be identified as old
state: root selection must be stable and intentional. No files are migrated here.

Owner-only permissions, ownership, flock and file/directory fsync are unverified
on target handheld/removable filesystems. FAT/exFAT mount permissions may make
this contract unavailable. Reject unsupported deployment; never silently chmod
original files or downgrade protection/durability.

## Card lifecycle

Ordinary Save/load/cancel use the borrowed Lifetime and never call start_once,
read/write the boot record, request entropy or draw RNG. Save and cancel retain
progress generation. Successful progress-replacing load increments it exactly
once after the existing logical apply/cache/map-input contract. The ring and
boot generation remain unchanged. After apply, a caller cannot disguise a failed
reconstruction as no-apply cancellation. This module does not prove guest apply
or map completion; the existing card state machine supplies those proofs.

No shutdown save of gameplay draws is needed by this particular next-boot policy.
It is not whole-machine snapshot restoration; snapshot/rewind restrictions remain.

## Tests and limits

Run `sh public/sfc-profile-boot-posix/run_tests.sh` from the project root. All
storage is newly created under this directory's `.build`; the exact SFC source
is authenticated read-only. No existing seed record, card or savestate is opened.
The legacy suite is rebuilt into this new directory as a separate executable;
its original source and previous test outputs are not modified.

The tests cover all eleven injectable phases for first/existing boot, complete
Lifetime failure invariants, pre/post-rename distinctions, later explicit boot,
first-use-only entropy, repeated-boot pre-I/O refusal, generation overflow,
corrupt/unknown records, stale pending, symlink/hardlink/FIFO rejection, unsafe
root/file permissions, root-lock aliases/lifetime and source rejection. The
production Lifetime runs 128 sequential host transactions with real kernel RNG
steps and Save/load/cancel checks after each transaction. Legacy wire/preparation
regressions include virtual-big-endian and full seed-domain codec coverage.

Hooks fail before phases; they do not emulate every syscall short-write/EINTR,
actual power loss, deployment getrandom availability, filesystem durability or
uncooperative concurrent mutation. No game run, native profile eligibility,
ordinary card durability, visual/audio behavior or new logging is claimed.

## Minimal native connection proposed, not implemented

1. Authenticate SFC and selected profile/BOOT inputs and preallocate all fallible
   native/card structures before reservation. Validate explicit policy/config and
   stable owned root; reject fixture options in product mode. There is no seed
   search, retry-until-nonlethal, source guess or PS1 fallback.
2. In the separately pinned new main copy, use the resolved root after current
   line 19919, before `session_reboot:` (19922). Call production startup once
   before `memcard_init_slots` (20460). Add a second, every-entry guard at the
   label before the current reset call (19930), so a goto cannot skip the
   later-host-reentry refusal.
   Normal title/menu VM transitions do not reenter this main label.
3. The current default_memcard_dir (3678) follows the executable directory.
   Do not silently use it as a stable product seed root across application
   replacement. Keep an explicit stable root and Runtime for the whole process.
4. Rebuild every dependent adapter/card TU against the new distinct namespace.
   The existing neutral Host and saber initial capability require boot generation
   one and fixed successful PST receipts. They cannot authorize a normal cold
   boot or generation two by renaming this new Runtime. New action-origin/profile
   qualification remains necessary. Ordinary card state-machine semantics can
   carry over without adding any seed API.
5. Keep unsupported encounter/outcome guards closed. These two modules complete
   an isolated boot reservation connection, not general playable product support.
