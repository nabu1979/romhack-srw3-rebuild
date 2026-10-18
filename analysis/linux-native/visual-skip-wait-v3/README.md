# Wait-v3: avoid clearing an already-empty host detector

This revision changes one function in wait_runtime.cpp. Original guest execution,
IRQ boundaries, source/native gates, cache/load timing proofs, deadlines, planner,
application writes/cycles, lifecycle, audio and diagnostics are unchanged. No new
license grant is made.

## Why this change

The successful wait-v2 run counted 30,137,835 boundaries outside the two selected
wait sites. Each takes reset_evidence. The actual O2 wait_plan object retains an
external Planner::reset call which clears about 258 bytes with rep stos. Audit
OFF removes counter increments but does not remove those full resets. Re-clearing
an already-empty detector is host overhead; its exact real-game cost is not yet
measured.

## Invariant and proof

Invariant at entry to reset_evidence:

`!native_evidence_valid` implies every semantic Planner field is default.

1. Initial Planner is value-initialized and native_evidence_valid is false.
2. There is exactly one planner.observe call in the adapter. Immediately before
   it, the adapter copies the native evidence and sets native_evidence_valid=true.
3. The only assignment clearing native_evidence_valid is reset_evidence. It calls
   Planner::reset whenever the flag was true, then clears the flag and CPU owner.
4. Planner may also clear itself during observe. Leaving the flag true then is
   conservative; it can cause one unnecessary clear, never a missing clear.
5. Rejection, generic duplicate mismatch, CPU-owner change, freeze, restore,
   begin/end and explicit reset all still invoke the same invalidation function.
   Repeated calls with false have no learned Planner state to erase.

Consequently, wrapping the original planner.reset call in
`if(native_evidence_valid)` preserves all semantic state after every invalidation.
Both flag and CPU-owner invalidation still execute every time. It neither omits
an IRQ notification nor allows a generic notification to plan/apply. No new
process-global permission or guest state is introduced.

The Python source test asserts the exact counts and ordering of the observe and
flag writers. The replacement reverses exactly to wait-v2; all other prepared
outputs are byte-identical. If a future revision introduces another Planner
mutator or clears the flag elsewhere, this proof must be renewed.

## Tests

The same old/new actual adapters run against pure fake devices in O0, O2,
O2/NDEBUG, UBSan and ASan/UBSan. Test-only introspection checks the full invariant
at every reset, including all previous adversarial native-owner/duplicate/epoch
cases. Test-only reset-call accounting checks:

- 1000 empty unrelated boundaries: old 1000 full resets, new 0.
- 1000 boundaries after a learned prefix: old 1000, new 1.
- 1000 explicit resets after release: old 1000, new 0.
- No stores, events or guest-cycle advances are introduced by these cases.
- A fresh prefix after invalidation cannot borrow the previous learning streak.

Both adapters pass the same 4094 assertions per mode. Exact opt-in decision and
application summaries are byte-identical. Test instrumentation is emitted only
to .build fixtures; it is absent from prepared production sources. No guest run
is performed by these tests. Reduced host reset work is proven; real speedup is
not yet claimed.

## Prepare and build

```sh
python public/visual-skip-wait-v3/prepare_wait.py \
  --source-root private/psxrecomp-bullseye \
  --boot private/project/disc/SLPS_025.30 \
  --generated private/project/generated \
  --output-root private/psxrecomp-visual-wait-v3 --private-root private
```

Output must be a new private path. Replace only runtime/src/wait_runtime.cpp.o
relative to the validated wait-v2 O2 link. Every existing header, shard and other
runtime source remains identical. Reuse the exact wait-v2 wait_plan object, native
IRQ object and patched shard172; do not substitute pre-v2 objects. The host CPU
profiler is not part of this revision. No new environment setting is required.

Use the existing fixed normal input and source-state checks. Require accepted
scope, actual present hold/resume, normal_end1/cancel0, expected next prompt and
normal exit. Keep rejection trials. Compare against wait-v2 with the same audit
setting and no CPU profiler. Application/decision counts should match when the
same route executes. Existing audio finalization remains unchanged; audible
listening is still unverified.
