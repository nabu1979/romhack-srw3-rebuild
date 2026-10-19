# Ordinary manual saber selection receipt

Private authored prototype, with no new license grant. `native_ready=false`.
This package has no runtime connection, battle admission, result publication,
RNG mutation, guest write, restore, or boot API.

The first finite case is the existing ordered Dra-C / GM saber numeric profile.
Its **actual original manual selected-weapon writer**, 89/02/01 at 11D89,
starts a candidate. The original paging/list formula must select secondary slot
1. The gate then follows the original weapon-display/counter-menu loop to
51/02 at 11D5E, where mapped menu value 0 / original raw 5001 selects Start.
Weapon-menu, defense, evasion, other choices and unknown paths revoke the
candidate; they are never converted into an attack. Raw 0 waits at 11D52 and
11D55 preserve the same candidate. The unrelated rifle 52 decision receipt is
not reused.

## Ownership and provenance

The noncopyable gate borrows the sole production Lifetime. It binds boot,
progress generation, operation serial and encounter epoch, plus exact main-VM
frame, six saved returns, original enemy caller return and authenticated live
code/table/script ranges. It captures both actors' whole metadata/robot/pilot
records, five roots, occupied map cells, terrain cells, scene and primary slot.
The ordered identities and adjacent distance 1 are restricted to the reviewed
numeric pair. Current coordinates and EN come from the real writer boundary;
no PST, initial absolute position, or historical current-EN value is accepted
as their provenance. EN is bounded by the unchanged source maximums.

Storage is conservatively nonaliasing with code, display scratch, the VM native
stack and the other captured roots. Unsupported geometry rejects rather than
reading an assumed root. This is not a general allocation-layout proof.

`prepare_start` / `check_start` issue and validate an opaque gate-bound receipt.
They do not authorize the ordinary producer: the later original event call,
its return, final live-record revalidation, source/backend eligibility and an
exclusive transfer into a battle owner are separate required steps. In
particular `check_start` does not read guest memory. A future consumer must
recheck the captured fields at its current boundary. The next unexpected VM
notification revokes the receipt, as do explicit invalidation and card/other
Lifetime lineage changes. Rejected calls preserve gate/output objects; an
intentional unsupported-path result is a successful revocation.

## Tests

Run `sh run_tests.sh` with the existing private SFC and BOOT inputs. All record,
menu, stack and card-root inputs are synthetic. Test-only entropy initializes
only a temporary test root, never a user's seed/save. The code reads the
existing full BOOT and SFC sources without extracting or saving game bytes.

- 3 independent original-instruction tests, normal Python and `-O`.
- 14 raw/operand cases over 12 nodes, including both raw-0 wait cases. Original
  primary/subdispatch, actual menu constructors and main continuation are
  evaluated together; helper side effects are not inferred from raw returns.
- Original 93BC4 paging writer and 6AE90 Start mapper run on synthetic RAM.
- 5,867 C++ checks in O0, O2/NDEBUG and ASan/UBSan: four adjacent directions,
  EN bounds, stale/foreign receipts, callback/code corruption, wrong actor or
  roots, unsupported choices, error atomicity, repeat selection, card
  cancellation/load invalidation and unchanged Session RNG.

The original display helpers are neither reimplemented nor generally certified
here. No new dynamic observation was added. This is a receipt for a finite
manual-choice path, not normal play or complete SFC battle support.
