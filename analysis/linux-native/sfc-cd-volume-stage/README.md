# CD pending/live volume: additional checkpoint state

2026-10-18. Personal prototype; no new license grant. Original runtime, ordinary
wire, saves and existing notices remain unchanged. This implementation is not
linked into a live game build yet.

## Confirmed source omission

The exact reviewed `runtime/src/cdrom.c` contains two independent uint8[2][2]
matrices, `cd_pending_vol` and `cd_decode_vol` (lines 1229–1230). Indices mean
`[CD input channel][SPU output channel]`:

| Value | Register bank and address |
| --- | --- |
| Pending L→L | index 2, 0x1F801802 |
| Pending L→R | index 2, 0x1F801803 |
| Pending R→L | index 3, 0x1F801802 |
| Pending R→R | index 3, 0x1F801801 |

Only bit 5 of index-3 write at 0x1F801803 latches all pending bytes into live
(lines 2949–2989). Other bits do not imply a volume update; ADPMute is not
implemented in this existing source. Every byte value 0..255 is legal; 0x80 is
unity, not an upper validity bound. Pending and live may differ legitimately.

Live values are applied after XA resampling (1422–1428) and to CDDA after mute
(1836–1840). The formula (1232–1245) separately arithmetic-shifts each scaled
input by 7, sums by output channel, and saturates to signed 16-bit. Changing
matrix order or latching pending during restore changes future sound.

The existing snapshot emitter/parser (3344–3482) includes neither matrix.
`cdrom_init` (2802–2892) also does not reset them. Static initialization to unity
occurs only at process initialization. Therefore an older snapshot cannot be
reconstructed by substituting unity, copying current live state, or assuming
pending==live. Unit tests demonstrate two distinct matrices with byte-identical
old CD snapshots, and that the old reader/reinitialization leave current matrix
bytes untouched.

## New wire and additive adapter

`cd_volume_wire.c/.h` provides an exact 32-byte explicit wire:

| Offset | Bytes | Meaning |
| --- | --- | --- |
| 0 | 8 | ASCII SRWCDV01 |
| 8 | 2 | little-endian schema 1 |
| 10 | 2 | little-endian total length 32 |
| 12 | 12 | zero flags/reserved |
| 24 | 4 | pending L→L, L→R, R→L, R→R |
| 28 | 4 | live in the same order |

Unknown schemas, headers, reserved fields, truncation, trailing bytes and missing
input are refused. Rejection leaves output unchanged. Preparing copies the data
into a detached one-use host value, so later file mutation cannot change it.
Encoding never copies a native struct or pointer. No allocation is needed.

`cd_volume_runtime.inc` is a prospective include at the end of the exact pinned
`cdrom.c`. Capture copies both matrices under the same exclusive checkpoint
lease as the other sections. Commit makes only eight scalar assignments and
consumes the prepared marker. It performs no guest register writes, latch call,
CD reset, audio queue flush, allocation, I/O or device service. A valid prepared
handle and a fully prepared outer transaction are host preconditions. Assertions
are removed by NDEBUG; the unique runtime coordinator must enforce ownership and
serialized lease validity before commit. Malicious host pointers/forged handles
are not a supported wire-input use case.

The existing `cdrom_snapshot_*` functions and their legacy/CDF2/CDF3 wire remain
unchanged. The new route must not call an old reader and then infer these bytes.

## Outer version and compatibility plan

For the next strict SFC bundle, reserve prospective section tag **0x17** for
this mandatory additional state, adjacent to the existing CDROM section, with
the title section still mandatory. The reviewed current header allocates tags
through 0x15; existing synthetic SFC preflight uses 0x16 for title. Recheck tag
allocation against the exact build at integration.

Use a separately gated prospective **SFC outer version 11** with an exact new
implementation identity and 21 canonical sections. Version 9 ordinary snapshots
and the existing version-10 synthetic reset preflight retain their old formats.
They are not silently promoted or migrated. A strict SFC restore missing CD
volume must reject before any mutation; a legacy bootstrap remains an explicitly
separate pre-owner route, never evidence of exact SFC restore compatibility.
Unknown/duplicate/misordered CD-volume sections and incompatible source/profile
identity must be rejected by the outer framing parser. Those outer changes are
not implemented by this small component and cannot be inferred from its success.

Capture existing CD payload and volume under one immutable emulation-thread
lease, then serialize them together. On restore, validate both, prepare the
entire machine, commit CLOCK before deadline-bearing devices, commit CD controller
and volume without device execution between them, restore the saved canonical
SPU/CD input queue, then reanchor presentation. Do not recalculate already-queued
PCM through the restored matrix: it was transformed when originally produced.

This fixes the identified eight-byte omission only. CD prefix/FIFO validation,
other omitted controller/host state (for example timed lid/configuration), other
device preparation, scheduler checkpoint reentry, and the complete transaction
still need their own accepted-domain proof. Successful matrix preparation is not
whole-CD or whole-machine atomic restore.

## Tests

`sh public/sfc-cd-volume-stage/run_tests.sh` runs O0, O2 and ASan+UBSan.
Each mode passes **29,742 new checks**, plus the unchanged upstream synthetic CD
FIFO/IRQ/DMA/snapshot compatibility test executable body. Tests include the real
pinned `cdrom.c` and existing fake-sector/SPU stubs; no game, real disc, save file,
new guest observation or internal SPU read occurs.

Coverage: each byte/each 0..255 value, actual MMIO matrix/latch behavior,
pending≠live, old-wire omission counterexample, old reader compatibility, no
inferred default after init, rejection-output preservation, detached input copy,
unaligned input, all header-bit corruptions, and exact next-sample computation
before/after restoration and after the next guest latch. These sample arrays are
synthetic arithmetic tests, not listening or new game-audio capture.

AddressSanitizer and UndefinedBehaviorSanitizer are enabled; LeakSanitizer is
disabled. Run host is x86-64, not hardware big-endian validation. Codec multibyte
fields are explicitly little-endian; matrix bytes themselves are endian-neutral.
Independent review was performed by the parent on the implementation, tests and
exact source spans. No must-fix was found; its valid-handle/serialized-lease
condition is documented above. A separate additional worker could not start due
to the active agent limit.
