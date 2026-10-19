# Exact ordinary post-movement marker source contract

Private authored offline test; no new license grant. No process attachment,
guest/save input, source-byte export or new runtime observation.

The source-qualified script site 800111F9 calls primary88/sub0A/parameter11.
The original dispatcher 8008FF00 selects 80093498, whose high-nibble branch calls
8007C064 with argument1 and the byte selected at 8013C13C. The helper reads the
byte at (pointer at 8013BD3C)+A0. If bit3 is set and argument is nonzero, it returns
without actor writes. Otherwise this fixed argument yields:

- actor word+4: OR 08000000 (byte7 OR8)
- actor word0: AND FBFFFFFF (byte3 clear4)
- every other byte and every other actor unchanged

Stores are at 8007C0F0 and 8007C0F4. The command returns6002, with operand unchanged;
the main dispatcher continues at111FC. Whole-instruction hashes cover the helper,
move dispatcher/handler, prior path and cancel routines. No game bytes are kept
here. Semantic names of the two flags are not assumed.

The frozen v4/v5/v6 token used Lease::unchanged for this writer. Synthetic original
instruction execution demonstrates that legitimate writes fail that check. The
native run006 fixed category move-record-control is consistent with this missing
writer, but it does not identify the actual guest command. The correction is
justified by source behavior, not by guessing an unrecorded runtime field.

The bounded MIPS evaluator is reused unchanged from sfc-normal-move-effects-source.
Tests run the actual primary dispatcher, subhandler and helper, including delay
slots. 3072 cases cover every mode byte, actor0/10/73, both relevant flag values,
and full metadata-array/occupancy/energy equality. The actual source writes are
checked against the two exact actor-word addresses; the skip branch writes none.
A further original move→mark→cancel sequence verifies the cancellation OR on the
post-mark record. 96 original-source sequences yield2016 frames fed to the v2
C++ Lease; O0, O2/NDEBUG and ASan/UBSan each pass44835 comparisons/checks.
The two Python tests pass normally and under -O. Leak detection is disabled;
ASan and UBSan remain enabled. Origin/eligibility remain explicit preconditions
as in the old finite source-effect feed. This is not every movement helper's
side-effect proof or battle authority.
