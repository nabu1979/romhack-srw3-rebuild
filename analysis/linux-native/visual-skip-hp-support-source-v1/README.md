# Static support-contract check after the final bounded classification

2026-10-19 UTC. The context companion recorded support=1 and the other four
context groups zero, with unchanged 20/1 replay and normal result/cleanup.
The short-circuit means the rejected opportunity did not test those later
groups. No additional subdivision or guest observation is made here.

## Callback identities

The current supported predicate first requires slot 3=5BE78 and slot 5=CC748.
Original registration and teardown have been revisited:

- 5B130 registers slot 3 at 5B144. The CC274 mode-0 path reaches it at CC4F4.
  VM7B/00 can also call that same registration routine.
- CC274 mode 1 installs slot 5 at CC534.
- 5B154 clears slot 3 at 5B170 only if it still holds its expected pointer.
  CC6F8 clears slot 5 at CC71C under the corresponding identity check.
- Generic 69758 writes a selected slot. Generic 69770 clears a selected slot,
  or all 16 when passed -1. The reviewed 80/07 and 7B/01 paths and whole-session
  teardown are outside the retained animation graph. The other inspected
  direct 69758 callsites choose slot 15.
- Helper 9's 77/00 retires task records; it does not call 5B154. No ordinary
  first-side cleanup or second reload was found to give slots 3/5 a different
  legitimate identity during the admitted HP interval.

This is a bounded direct/generic-writer audit under the existing alias and
resource-ownership qualification. It is not a new proof covering arbitrary
indirect writes, nor evidence that either live callback check passed.

### Correction to earlier wording

visual-skip-semantic-runtime-v1/callback-source-reaudit.md item4 incorrectly
combined the mode 0 call to 5B130 with mode 1's slot 5 registration. Its later
sentence attributing both slot 3/5 changes to CC274(1) has the same scope error.
The correct split is given above. The setup executes both 70/08 modes in order;
the existing expected callback identities are unchanged. The original document
is preserved, and no runtime guard is changed to accommodate the wording error.

## Six plain-word qualifications

The linked wait-v2 memory.c checks these six aligned KSEG0 words:
80157428,8015742C,8015A434,8015A438,8015D954,8015D958. They cover queue words and
the ordinary descriptor HP/max/EN word spans. Their fixed addresses are within
the helper's allowed 8013C810..801FFFF0 range, do not cross a four-byte boundary,
and lie on pages 0x157,0x15A,0x15D. The private BOOT text image ends at 8013C800;
none of these words overlaps that source image.

These static address facts do not establish all of plain_word's conditions:

- The CPU must be the one bound to the memory status-register pointer, with
  cache isolation clear, RAM size 2 MiB, no active host/DMA store, and no overlay
  pending-cycle callback. The helper reads these existing runtime conditions
  and does not change them.
- None of the three pages may be watched as overlay code or have retained
  execution-page evidence. Watches are set by ordinary runtime registration/
  validation. The interpreter records executed instruction pages. The original
  RAM store path can clear pre-write execution evidence and advances watched
  page generations. Merely being a known data address does not prove these
  runtime bits clear at the qualified instant.
- Existing host-write wrappers bracket the ordinary write with a depth count.
  The main runtime binds the status pointer to its CPU. Those source facts are
  not a per-opportunity proof of the live pointer/depth/status conditions.

The linked object map and exact runtime-source hashes are recorded in
source-validation.json. The identical dirty-interpreter source copy used in
the earlier read-only audit was checked against the actually linked original.
No live runtime flags, guest contents, CPU pointers or page bitmaps were read
or emitted for this analysis.

## Disposition

The exact failed support member and side remain unestablished. The static
address tests provide no correction to make, and the callback review provides
no supported alternative identity. Keep the existing partial 20/1 behavior,
HP comparisons, task/phase/frame guards and fail-stop contract. There is no
further diagnostic or relaxation in this package. Continue ordinary-battle
integration rather than making unsupported skip changes.

Source verification records hashes and selected original instruction-comment
matches against BOOT, not game bytes. The earlier source-only negative
findings and all trial artifacts remain unchanged.
