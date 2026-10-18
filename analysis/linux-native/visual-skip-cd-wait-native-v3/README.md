# CD wait native v3: already-unarmed reset fold

This private experiment changes one host adapter predicate order. When the CD
edge-sequence recognizer is already unarmed, IRQ notes return before repeating
reset. All armed unsafe, reentrant, wrong-owner and wrong-order paths still
clear learning. The original caller computes the same safe predicate, calls the
VSync note and runs the entire original IRQ implementation. No IRQ verdict is
cached and no event/device work is skipped.

## Boundary invariant

At any boundary where an external note can execute, sequence_armed=false implies
initial Planner state, sequence=0 and owner=null. The only false writers are
initialization and common reset. planner.observe changes host-local state, then
rearms without any callback opportunity. Thus this is a boundary invariant, not
an assertion about every instruction inside that callback-free operation.
During an actual commit, the first reentrant armed note still resets. Subsequent
unarmed notes only used to rewrite the same semantic state; commit completion
does not rearm or change Planner. Lifecycle and refused-backedge resets remain.

The patcher checks the whole original source hash and all state-writer anchors,
then replaces one exact block. Reversing it restores the original byte for byte.
No header, guest shard, clock API or original IRQ source changes. No new logging
or permission flag is added. The source condition remains identical for all
armed observations and all four-loop learning/event bounds are retained.

## Tests and build

O0/O2/NDEBUG/UBSan/ASan tests compile the real old and new adapters with the same
fake host and planner. Test-local headers expose Planner fields for semantic
comparison; production headers are untouched. They compare meaningful planner
and CPU timing fields, counters, source/owner/lifecycle state and complete
synthetic RAM. The CPU comparison covers GPR/COP0/HI/LO and load/absorption/GTE timing fields;
PC, GTE data registers and accessor pointer addresses are not dynamically
compared. C++ padding is excluded. API call-order tracing is not implemented;
API counts and resulting state are compared. The one-anchor change and static
callback-boundary proof cover those unchanged paths.

Cases cover already-unarmed safe/unsafe/busy notes; every one of19 edge positions
invalidated while armed; wrong owner/order; reset followed by fresh four-loop
learning; fresh-validation failure; lifecycle changes; and two consecutive
notifications reentered from the actual fake commit helper. All original adapter
regression tests also run unchanged on both revisions. Leak detection alone is
disabled under the ptrace supervisor. No actual guest data is used by these tests.

The isolated O2 build compiles cd_wait_runtime.cpp only and reuses461 of462
objects. Original sources, headers, objects, binaries, state and historical SFC
snapshot are hashchecked before and after. Independent review confirms the
one-anchor code change and one-object difference. The original and new O2
objects retain the expected predicate order; the early return avoids calling
out-of-line Planner::reset only when already unarmed.

    sh public/visual-skip-cd-wait-native-v3/run_tests.sh
    python3 public/visual-skip-cd-wait-native-v3/prepare.py \
      --output private/NEW_PREPARED
    python3 public/visual-skip-cd-wait-native-v3/build_o2.py \
      --prepared private/NEW_PREPARED --output private/NEW_BUILD

The executed binary is private/visual-cd-wait-native-o2-v3/SRW3_UI_Native_Prototype,
SHA256 a3cda537b7ccd06b977bc9c5b2e991426185c80befdefd271d464f470658330f.

## Fixed-battle outcome and remaining performance limit

The unchanged two-endpoint host timing harness, with only this new binary pin,
performed one ordinary one-frame Square on copied slot7 and ordinary_hits.

- begin1 / normal_end1 / cancel0; existing present held then resumed
- CD backedges246971, admissible222488, planned34082, applications34082, refused24483
- existing VSync130305 applications
- fixed SFC3/325 and2/357; one original commit completion; next prompt; exit0
- full before and completed images match the immediately preceding v2 trial
- all five CD outcome counts and VSync count match that v2 trial exactly

Observed wall6.000253695–6.000385965s and aggregate process CPU6.05s compare to
v2 wall5.923514005–5.923799966s / CPU5.98s. These single sequential trials do not
show speed improvement; the roughly77ms wall difference is within endpoint
polling uncertainty and normal host variability. The reset fold is semantically
safe under the proved boundary contract, but it did not demonstrate useful
shortening. No claim of CPU percentage, whole-guest-state equivalence or
physical-device performance follows.

The CPU endpoints sum all process threads at10ms resolution. Begin/end detection
has50/100ms polling granularity and includes resumed presentation after release.
The raw /proc line and absolute host CPU counters are not retained. Runtime and
control allowlist are unchanged; only fixed existing outcomes and host deltas are
used. SDL dummy means audible cleanup remains unverified. The quit command
reported busy/frozen and the process then exited0, without forced termination.

Next work should not enlarge IRQ caching or relax source/device bounds because
this small fold did not help. A separate approved investigation must identify a
material remaining host-computation component or another exactly recurrent wait.
