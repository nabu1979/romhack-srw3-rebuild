# Retained ordinary movement run005 rejection

Private prototype report; no new license grant. Native-ready remains false.

The diagnostic-only v5 binary passed its four-TU build, 460-object link and source
readback. The token and wrapper have exact reverse checks to frozen v4: guards,
state updates and success logs are unchanged. Only fixed failure names were added.

Cold boot reserved generation 5 in the same test root, with no entropy request.
Ordinary CONTINUE completed on a separate copy of the existing SYS test card.
The UI again selected Gundam, Move, then an empty-looking tile five spaces upward
inside the displayed green movement range. The ordinary confirmation input
caused game exit 86 / harness exit 1. The existing rejection line now identifies
`action-dispatch / move-record; no fallback`.

This identifies a Lease-owned 16-byte actor-record comparison as the rejecting
host check. It does not identify the command/field or prove a game defect. The
original writer and the checker expectation still require comparison; record
fields must not simply be ignored. No guest/PC/register/RAM/RNG values or success
logs were added. Private controls, screenshots and complete run005 output are
preserved. This report contains no copied game/save bytes or seed values.

One candidate was created; no weapon/confirmation pending stage, publication or
completed battle occurred. Ordinary load and candidate creation checked full ring
equality. The fatal exit did not emit a successful process-exit ring check, so
that exit invariant remains unverified. Input sources and source cards remained
unchanged. No PST, ordinary Save or battle confirmation was used. Movement
completion and the second menu were not reached/proven. Original PS1 movement
and costs remain in place. This run is not a controlled performance comparison.

Independent original-instruction evaluation over synthetic RAM is frozen at
sfc-normal-move-effects-source. Its finite destination/planner/step/cancel cases
pass the Lease; it does not cover every caller/helper effect and did not by itself
explain this native rejection. Further static writer analysis continues.
