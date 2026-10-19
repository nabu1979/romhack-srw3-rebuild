# Original movement instructions versus the candidate Lease

Private authored, offline synthetic tests. No new license grant. This evaluator
has no process attachment, guest observer, save-input or native mutation API.
Frozen v4, original game source and cards are unchanged.

The actual authenticated MIPS instructions for destination writer 88/02, path
planner 88/04 (including its direct planner helper), step/terminal handler 88/05,
interpolation 88/06 and cancel 88/08 (including the renderer helper) run over a
fresh synthetic 2 MiB memory. Code fetch requires named source spans and exact
current bytes. Unknown instructions/helpers, unaligned/out-of-bounds access,
control in a delay slot, division by zero, signed overflow and budget exhaustion
reject explicitly. There are no successful opaque-helper stubs in these runs.

The resulting synthetic actor record, occupancy, path, direction/cursor,
interpolation and EN fields are passed through a little-endian test pipe to the
frozen C++ Lease. Four directions, lengths 0/1/2/5 and costs 0/5/255 give 48 cases
and 960 frames. All 21267 comparisons pass at O0, O2/NDEBUG and ASan/UBSan.
Each frame first submits a bad selected identity and verifies full host View
preservation, then accepts the original-source result. Source result/coordinate,
path, terminal costs and cancel restoration also have direct Python assertions.

Eleven evaluator unit tests cover taken/not-taken branch delay, load delay,
write-after-load, load in a branch slot, jalr target/link overlap, jal link,
signed division HI/LO, unsigned multiplication, signed loads/zero register,
rejection/budget/source identity, and signed-overflow versus unsigned wrap.
Those 11 tests and 2 source-effect tests pass in normal Python and Python -O.
This bounded evaluator is not a complete R3000 or device emulator. The test
cases use explicit, valid synthetic memory layouts and no real game/save values.
LeakSanitizer is disabled because this environment rejects its ptrace-dependent
exit check; AddressSanitizer and UndefinedBehaviorSanitizer remain enabled.

## What the comparison establishes

The finite post-planner empty-destination movement/cancel effects agree with
our Lease across these cases. Their expectations are no longer only a second
hand-written success fixture. This does not explain v4 native run004 by itself.
The fixed v5 host failure classification is needed to identify its rejecting
component without collecting live guest values.

## Still conditional

Caller/actor qualification, origin writer 88/00 and accepted destination
qualification 88/03 are explicit setup preconditions here, not fully evaluated
proofs. Cursor renderer 88/01, arbitrary collision/occupied destinations, special
movement/effect branches, all scheduler/device behaviour and every campaign are
outside this comparison. The independent raw/operand/main-continuation contract
remains in sfc-normal-move-action-source. No guard is relaxed by these tests.
Original PS1 movement and cost behaviour remain in use; full SFC movement is a
separate requirement. No battle capability or native-ready claim is introduced.

Run `sh run_tests.sh`; it uses disposable /tmp files only for synthetic streams
and test binaries. `verify_sources.py` verifies source identities and frozen
Lease files. Source material is read locally and is not copied into this folder.
