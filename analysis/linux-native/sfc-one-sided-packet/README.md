# Single primary resolution for a no-counter response

2026-10-18. Private authored prototype; no new third-party license grant.

This pure value component resolves exactly one SFC ordinary primary packet when
all caller-declared guards match the narrow initial enemy policy00 / every mount
out of range / no unavailable-resource candidate case. It consumes no counter
random numbers. The result is always runtime_ready=false.

The source selection path returns response0400. The D15D secondary gate excludes
that value; 0C00 and special/status cases need different contracts. Source spans
are hashed in source-evidence.json. Current policy continuity is not inferred
from the source's initial record, from the PS1 FB action, or from a saved frame.

Input declarations do not prove live eligibility. A future owner must establish
source identity, current role/status, all candidate ranges and resource effects,
current caller/actor ownership, direction, and the no-secondary PS1 publication
ABI. Zero secondary fields here are proposed values, not live producer proof.
There are no guest writes, source readers, resource commits, or save operations.

Tests compare exact RNG state and the primary packet to one invocation of the
existing owned-packet component across 1024 seeds, three HP domains and three hit
rates. Seven rejected inputs preserve RNG/output. O0, O2 and ASan+UBSan each pass
101376 checks. This checks the chosen schedule, not the caller declarations or
an entire game battle. Existing dependency licenses are unchanged.

Run: sh public/sfc-one-sided-packet/run_tests.sh
