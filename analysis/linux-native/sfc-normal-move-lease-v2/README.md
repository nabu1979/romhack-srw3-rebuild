# Ordinary movement Lease v2: exact post-mark

Private authored candidate validator; no new license grant. No guest, RNG, card,
restore or battle mutation API. The old Lease remains frozen.

Adds one completed-phase post_move_mark call for the source-qualified 88/0A/11
handler return. When the pre-call mode byte bit3 is clear, the expected record
is changed exactly: byte7 OR 8 and byte3 AND ~4. When it is set, all bytes stay
unchanged. The complete record, occupancy, energy, path, identity and coordinates
are then compared before committing host state. Any failure preserves every
semantic View field. The token caller must authenticate the source, parameter,
call/return, selected actor, mode pointer and pre/post mode byte.

The one-call guard belongs to this finite move transaction. The accepted source
graph visits the marker once after movement and before the second menu. Menu
input/direction loops do not revisit it. Second-menu cancellation invokes the
original 88/08, whose OR 04000000 is applied to the post-mark record, then revokes
the candidate. A new qualified actor selection gets a fresh Lease; invalidate
and a subsequent independent movement/mark are covered. This is not a rule that
the original game forbids repeated moves or revisiting menus.

Tests retain the old map-edge/direction cases and add both suppression branches,
all byte3 values, actor slots 0/10/73, each record-byte corruption, cancellation,
repeated-mark rejection and new transactions. O0, O2/NDEBUG and ASan/UBSan each
pass 416424 checks. Leak detection is disabled in this executor; address and
undefined-behavior checks remain enabled. Independent original-MIPS comparisons
are in sfc-normal-move-postmark-source.
