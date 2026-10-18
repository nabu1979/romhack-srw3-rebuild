# Rifle endpoint under the neutral v2 host

New independent copies; frozen originals are unchanged. No new license grant.
The adapter body and source contract constants are byte-identical to the frozen
shared-rifle version; its header changes only the explicit Lifetime include to
v2. `create_components.py` is a read-only exact migration checker.

`rifle_endpoint` borrows the neutral Lifetime and owns only authenticated source,
progress-derived transaction state and the existing rifle-specific FixtureGate.
It retains exact static/native ranges, accepted-buffer digest/size, final commit,
confirmation checkpoint, original Circle and current admission guards. It has no
file/entropy/bootstrap API. Setup completes all authentication/allocations before
publishing source state. Every native entry first runs the common backend and
this endpoint's unchanged static checks. Selected-profile routing, post-barrier
reprepare/store/accept and irreversible post-admission restore block belong to
`sfc-profile-neutral-runtime`. Card invalidation clears transaction/receipt only.

The old binding digests identify the frozen reader/packet/source rules. The new
wrapper/endpoint and v2 include closure are independently pinned by the neutral
module's manifest; the old digests are not claimed to authenticate new code.
The actual production-link test authenticates the complete source pair and fixed
wire using this endpoint; native game execution remains the parent's next step.
