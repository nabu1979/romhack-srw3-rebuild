# Production-boot Lifetime candidate

Independent private prototype; no new license grant. Frozen v2 remains unchanged.
This module is not connected to the game or a product default.

The explicit copy uses `srw3::profile_session_production`, so it cannot silently
bind a v2 adapter or coexist under v2's ABI. `verify_migration.py` checks the
entire header/implementation against pinned v2 with this closed delta:

- Rename the namespace and add the authored-file comment.
- Remove `TestBootstrap` and `initialize_test_once`, including its implementation.
- Grant the new `profile_boot_posix::Runtime` private initial-publication access.

Every battle/card transition body is unchanged. Exactly the two existing profile
tags remain; unknown profiles reject. The copy retains noncopy/nonmove identity,
opaque owner/generation tickets, one publication per transaction, causal cleanup,
card/battle exclusion and no mutable ring/reset/restore interface. The tags are
not proof of source, actor, outcome or cleanup eligibility.

Only the new POSIX Runtime can start this Lifetime. It owns that Lifetime and
its root lock together, reads no original card data, and publishes the verified
prepared ring only after a durable next-boot reservation. No public arbitrary
PreparedBoot setter or fixture initializer exists here. Boot generation comes
from the durable reservation; it is not hardcoded to one. Progress starts at one.

`../sfc-profile-boot-posix/run_tests.sh` exercises the production copy at O0/O2
and ASan/UBSan, using injected entropy and synthetic temporary storage. Its
lifecycle tests cover 128 sequential alternating named-profile host transactions,
real kernel ring stepping, refusal invariants and ordinary Save/load/cancel
continuity. These are host contract tests, not source-qualified game encounters.
Existing v2/native source receipts still need explicit production adapters and a
full dependency rebuild before native connection. No fixture guard is weakened.
