# PS1 native binding v7

Runtime bridge for the original per-battle no-animation branch. This package is
separate from the preserved v1 through v6. The post-commit lifetime split is in [POST_COMMIT_EXIT.md](POST_COMMIT_EXIT.md).
The enemy opaque-ancestor
proof split is in [OPAQUE_PREFIX.md](OPAQUE_PREFIX.md). Predicate-hook routing
and the all-hook audit remain in [RUN017_FINDINGS.md](RUN017_FINDINGS.md).
The bounded post-join continuation is in [RUN016_FINDINGS.md](RUN016_FINDINGS.md). The earlier finite
stack correction is in [RUN015_FINDINGS.md](RUN015_FINDINGS.md). The earlier prelude proof boundary
is retained and documented in [RUN014_FINDINGS.md](RUN014_FINDINGS.md).

Build the same three translation units:

- native_binding.cpp
- native_source.cpp
- native_bridge.cpp

Use `../ps1-native-input-v2/native_input.cpp` and its include directory,
`../ps1-native-no-animation-v1/no_animation.cpp`, the existing route-recipe
notifications header, and the runtime include directory. No new external
library is required. The four C ABI entry points and generated hook sites are
unchanged. Do not link input v1 alongside input v2.

The new source distinction retains fixed anchor authentication while explicitly
marking unknown external prelude script provenance. Before changing any branch,
the binding must reacquire the exact fixed calc/branch owner. All original
prelude processing is retained. Unknown stack changes and unrelated interactive
paths fail closed. The exact E8/FFF5 push now creates a host-only frame receipt. Only E7/03 popping
that owned top frame is recognized as the original dynamic return; its complete
pop/publication contract and a new four-byte subhandler table pin are required.

The first token discard reason is a fixed enum only. Audit remains opt-in through
`PSX_SRW_NATIVE_SKIP_AUDIT=1`. There are no added guest-value logs, game writes,
new observation sites, or host output-skip scope.

## Rearm

The original 89/05 native entry, native tail and VM return must all complete.
Only then does the binding pass the authenticated same-token commit receipt to
input v2's `watch_exit`. Original 11E94/08 must then pop the shared battle script
with its exact SP/RA, prefix, depth, return operand and F000 return contract.
After commit, a distinct exit-watch state retains base identity and ordinary
native VM call pairing while original postlude instructions execute. External
postlude source remains explicitly external. The action owner has ended; the
confirmed token cannot be imported again. The exact fixed outer exit must
reacquire current/active-return provenance. The binding consumes that receipt
and increments `completed` (meaning shared battle-script exit, not map readiness).

Input retains its lock after this exit. Only a later independently authenticated
51/52 prompt with pinned live script and prefix provenance opens a new input floor; it still requires a new release and Square
press. Unrelated original VM activity cannot unlock it. The legacy `finish`
map/menu-ready proof is never called or weakened. Restore, root change and
cancellation invalidate ownership rather than carrying a receipt across timelines.

## Source and tests

The original BOOT/code pins, three exact OpenBIOS 16-byte finite variants and
lazy first-prompt code certification are retained. OPENBIOS_VARIANTS.md documents
the original evidence. Dynamic scenario-script provenance is intentionally not
asserted or reconstructed. The branch still requires exact known anchors and
normal native result/commit ownership.

Run `sh run_tests.sh` for O0, O2, NDEBUG, UBSan and ASan host tests. The script
reads private BOOT bytes for static hash checks only, and compiles no guest game
code. Test binaries stay under this package's build directory. No game execution
or GitHub write was performed for this package.

## Explicit runtime coverage limit

Enemy slot07's external outer caller is now represented as an opaque identity,
with full equality/bounds/epoch/root ownership. Current script, final base
return and deeper active returns retain their individual source proofs. Host
qualification is not a claim of successful enemy gameplay; actual runtime and
result comparison remain separate. Other unknown scenarios and modified BOOT
script bodies may still fail closed. See OPAQUE_PREFIX.md.

The `completed` counter advances at the authenticated outer script exit; audit
prints it on the next existing audit trigger (for example, a later fresh input
acceptance). Commit completion by itself never implies that counter advanced.

Validation results are recorded in manifest.json and build/host-tests.log.
Actual game qualification is not claimed by host tests.

## Post-join original shared scope

External current/stack provenance remains explicitly external. After original
89/0A returns, only the fixed 11E69/06 call and the exact 17026 EE17, FF0C,
FFF6 chain can open the new transparent scope. The two captured return slots
11E6E and 1702E remain owned. Original native instructions execute normally;
new calculation/commit or interactive/animation entry cancels the request.
E7/03 must return to pinned 1702E; fixed EE18, 11/00 and 08 must then return
to pinned 11E6E before original 89/05 can be admitted. Before commit, no other external
post-join call is admitted. After authenticated commit, POST_COMMIT_EXIT.md
defines the separate passive exit watch. See RUN016_FINDINGS.md for precise source evidence
and the unchanged result-publication contract.

Final host validation is recorded in manifest.json and build/host-tests.log.

## Shared predicate hook routing

The generated D0/02 predicate hook serves every original call. Only the owned
Machine::testing call can request the one-shot local predicate choice. Other
phases return zero and leave the original predicate intact. A duplicate of the
already selected owned call still rejects. Source/timeline checks and every
ordinary VM dispatch/return ownership check remain active.

Final v7 validation: all five modes passed 5654 checks. Independent static
review found no blocking safety or lifecycle issue. See manifest.json and
build/host-tests.log.
The documented modified-BOOT-ancestor post-exit limitation stays fail closed.
v1 through v6 are preserved.
