# Ordinary saber writer-to-producer receipt

Private authored prototype. No new license grant. `native_ready=false`.
This finite receipt is host-tested and not connected to a game runtime. It has
no result publication or battle-owner/RNG mutation API.

This supersedes the standalone Start-only selection gate for future integration.
It retains the actual manual 89/02/01 writer and Start mapping, then follows the
first original scene-event invocation and its return to ordinary 89/04 at
11E4F. It must be paired with the existing numeric/source eligibility checks and
an exclusive transaction in the **same** production Lifetime.

## Source-qualified path

The 34 nodes / 36 raw-operand cases include both raw-0 waits, 12779's finite
context-0 return, 1700A's first event call and the two ordinary 85/1C branches.
Scene 9's loaded body must exactly match SHA-256
e5ba4c27386564b7f9c24d54d975d4941c1720b01b280b8a7825e91026e19454,
10748 bytes at [8019141C,80193E18). The current scene-table pointer and mode
root's scene byte are checked; BOOT defaults alone are not treated as live
source. Other contexts/branches are unsupported.

The original FF0B selects event 11; FFF5 pushes 17012 and clears flag bits F00.
The authenticated first command E7/03 saves its operand as the later event
continuation, sets flag 100, clears/pops the return, and resumes 17012. The
remaining event body is never accepted by this receipt. Parent-provided static
source tests are pinned, not replaced with a guessed no-op event.

Both VM caller prefix and each nested push/pop/depth are checked. Raw result,
post-handler operand and main continuation are independently evaluated from
original instructions. A result alone cannot authorize a different script.
The receipt is checked again at the producer's actual subdispatcher frame,
including restored caller stack, source, captured records and selected slot.

## Corrected storage bounds

The frozen Start-only package incorrectly used a hypothetical 128-row range
for both robot and pilot tables. That can reject the original tightly packed
layout. It remains unconnected and preserved. This revision describes the
**maximum address actually read in this finite receipt**, not a table capacity:

- Metadata: 74 records of 16 bytes, the reviewed actor-slot domain.
- Robot: selected rows 22 and 9, complete 30-byte records; root-to-last-read
  envelope is 23*30 bytes.
- Pilot: selected rows 22 and 9, complete 12-byte records; envelope is 23*12.
- Occupancy and terrain roots: existing bounded map domains; selected cells are
  retained. Mode root: only its source selector byte +12, envelope 13 hex.
- Whole selected records and every root pointer remain sealed, together with
  exact current coordinates/EN. No unknown record bits are ignored.

These read/protection envelopes must not alias each other, the authenticated
scene body, display scratch, code, or the native stack. They do not certify a
writer's access to any unreferenced table row. Later battle-reader/prepared
writers retain their own bounds, source and frame guards. The original BOOT
root layout is a positive synthetic regression; overlapping roots are negative
cases. No table capacity is inferred from that positive example.

## Validation and remaining integration

Three Python source tests pass normally and with `-O`; 36 independently derived
cases feed C++ tests. O0, O2/NDEBUG and ASan/UBSan cover the entire synthetic path,
record/source/scene changes, wrong callbacks, malformed stack pop, later-event
entry rejection, waits, ordinary-load cancellation/success and ring continuity.
See `validation.json` and `tests.log` for exact counts.

`belongs_to` lets a borrowing adapter reject a gate from another Lifetime.
`prepare_producer` alone is not sufficient: the native consumer must call
`check_producer` at admission, retain exclusion through the new owner operation,
and invalidate/consume the gate only after successful ownership transfer.
The source/neutral-state/actor/weapon arithmetic and nonlethal commit/cleanup
contract remain separate. No all-campaign, special/MAP, or display-helper
side-effect completeness is claimed. No game bytes/save data are stored here.
