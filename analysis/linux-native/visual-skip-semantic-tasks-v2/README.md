# Fixed-entry task shape revision 2

This source-bound correction preserves v1 and all old binaries. No new guest
logging, original instruction changes, task omission, or license grant.

The old guard incorrectly treated the BOOT76 command operands as their final
queue entries. Original76/05 installs parent1 and ORs flags0x40;76/06 installs
parent4 and also ORs0x40. Both first OR0x10 and can XOR0x100 according to the
original side/mirror branch. Consequently the fixed starts own ID5/6→parent1
and ID7→parent4. The permitted pending halfwords are exactly A053/A153 for ID5
and AE51/AF51 for IDs6/7. Unknown bits are not masked away. Both mirror forms
have the same ownership; this guard does not infer which historical mirror
branch ran from the current pending entry.

Every occupied ID5/6/7 now requires its exact parent, even with relation flag8
clear: F008 FA/43 directly reads the parent and may set/clear flag8. Flag8 is
allowed only on those occupied known tasks; all other records still reject it.
Thus manual parent records1/4 terminate each allowed chain after one hop. The
manual record byte bounds remain unchanged; FF was not added as an exception.
Original5EE90 clears activation, streams, parent byte and flag8. Fully retired
records therefore need no parent identity; original FE preserves the parent
and active fields and remains admitted with its known zero-pointer endpoint.

All original task roots/continuations, secondary-stream refusal, pending count,
duplicate/replacement refusal, allocator/pool identities, exact interval
coverage and private-signal constraints remain. The reader still takes the same
three fixed blocks and performs no writes or guest calls. The current shape is
not a complete independent proof of arbitrary renderer or kernel state.

See ../visual-skip-semantic-runtime-v1/task-relation-source-review.md for the
source argument transformations and retained writer/cleanup closure. The v1
README's raw pending flags and parents0/1 are superseded only by this revision;
v1 remains preserved as historical failed preflight evidence.

Tests: debug, O2, O2/NDEBUG, UBSan and ASan+UBSan each passed the original refusal
coverage plus exact parent, one-hop, transformed pending flags, mirror forms,
wrong-parent/unknown-bit, retirement and terminal-active cases. See tests.log.
The successful pure tests do not assert live admission or acceleration.
