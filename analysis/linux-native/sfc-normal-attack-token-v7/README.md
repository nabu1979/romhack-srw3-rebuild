# Ordinary attack candidate v7: exact post-movement record update

Private authored prototype; no new license grant. Native-ready remains false;
there is no battle admission, resolution, RNG draw or guest-writing API.

Adds the authenticated 111F9 / 88/0A/11 post-marker to the existing finite move
route. Before its original call, the mode pointer at8013BD3C and byte+ A0 are
bounded and captured. The byte cannot alias any actor record or the caller's
stack region. After the original return, pointer and entire byte must match.
The v2 Lease then checks the exact conditional record update established by
sfc-normal-move-postmark-source. Both host record copies are synchronized only
after successful comparison; every other record byte remains checked. Mode-root
and post-mark failures have fixed names, with no logged guest values.

semantic_recipe.py reverses the bounded additions exactly to frozen v6. The
199 stationary nodes and85 movement nodes/135 return cases are unchanged and
still compared with original instruction evaluation. The new helper is already
inside the existing authenticated RAM source spans; no code pin was removed.
The original PS1 movement and cost implementation is retained.

The one-marker guard is per movement transaction, not a new rule for the original
game. In this accepted source graph,111F9 appears once after successful movement
and before the second-menu call. Direction/input loops stay inside the menu.
Second-menu cancellation performs original88/08 on the post-mark record, then
revokes the candidate. A subsequent qualified selection creates fresh state.
The initial91/01 writer at111A5 precedes111B0's move-route selection and the
11A8E Lease capture. The cancelled cursor path revokes at11A99 before a return
could re-enter111A5 with a live Lease; no general initial-role lifetime is inferred.

Tests cover write/skip mode branches, post-mark host-record synchronization,
second-menu cancellation, other-actor preservation, invalid/alias roots, changed
mode pointer/byte, unintended record bits and full failure-state/output equality.
O0, O2/NDEBUG and ASan/UBSan each pass42108 checks;2586 source checks also pass.
Leak detection remains disabled in this executor. Independent original-MIPS
post-marker and move→mark→cancel tests accompany the v2 Lease.

Frozen run006 reported move-record-control, not an actual command or field.
Source proves this previously missing writer; that run alone does not prove
it was the rejecting command. Native pending-menu validation is the next check.
