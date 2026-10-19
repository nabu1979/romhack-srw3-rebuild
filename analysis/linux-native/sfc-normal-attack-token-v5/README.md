# Ordinary action candidate v5: fixed failure components

This private, unfinished prototype changes only fixed failure classifications of
v4. It grants no battle capability (`native_ready=false`). Original PS1 movement
and its costs remain in place; full SFC movement is a later requirement.

`diagnostic_recipe.py` checks the exact forward transformation and exact reverse
of both production token files. All guard expressions, success paths, guest reads,
and state updates are identical to frozen v4. Fourteen fixed error names distinguish
movement initialization, VM return membership, destination writer, Lease rejection
components, logical value, movement kind and completion. No address, register,
actor, RAM, RNG, seed or success-event logging is added. An error identifies the
host check that rejected; it does not establish a game defect.

The existing 199 stationary nodes and 85 movement nodes / 135 return cases remain
source-qualified. Unknown paths revoke the candidate or fail closed as before.
Two existing corruption tests now assert precise occupancy/path classifications;
all 33893 checks pass at O0, O2/NDEBUG and ASan/UBSan. Sanitizers use the existing
`detect_leaks=0` setting required by this environment.

Run `sh run_tests.sh`. Source verification also checks the diagnostic recipe and
frozen v4 manifest. No game is launched, no real seed is generated, and no save is
read by these synthetic host tests. Tests read authenticated source material only.
Host failure leaves output/state unchanged; post-handler guest changes are not
rolled back and must not be described as guest failure atomicity.

The separate v5 runtime carries the fixed names into the existing failure line.
Native move completion remains unverified at this freeze; v4 run004 is preserved.
All additions are privately authored. No new license grant is made.
