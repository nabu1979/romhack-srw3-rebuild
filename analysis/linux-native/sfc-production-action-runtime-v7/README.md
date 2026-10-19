# Production-host ordinary-menu probe v7

Private authored prototype; no new license grant. Pending-menu experiment only;
native-ready remains false and battle/restore endpoints remain fail-stop.

Composes action-token v7 with the same production Host, durable boot reservation,
ordinary card bridge, main and generated VM callbacks. The action token borrows
the one Lifetime. No new guest logging, success event or callback is added.
The wrapper reverses exactly to v6 after removing two fixed failure names and
the version selector. The semantic change is the source-proven post-movement
record update in the new v2 Lease/token; this revision is not diagnostic-only.

Required action selector: SRW_SFC_ACTION_RUNTIME=normal_menu_pending_v7.
Other ordinary card/boot/source/root requirements are unchanged from v6. A fresh
copied-card run and the same explicit reservation root may be used for the next
cold-boot generation. Never copy or restore a PST. The bounded native goal remains
CONTINUE→first-menu Move→empty destination→second-menu Attack→weapon/target→
confirmation pending. Do not confirm battle. Unknown paths revoke the candidate;
this experiment does not establish general SFC campaign or movement behavior.

Build CLI: python3 public/sfc-production-action-runtime-v7/build_o2.py --output
/tmp/sfc-production-action-native-o2-v7. The output must not exist. --verify-only
performs identity/recipe/header checks without compilation, execution or seed use.
The build recompiles four TUs: card/action wrapper, backend, token v7 and Lease v2;
460 objects are linked,456 reused, two old wrappers removed.27 dependency headers
are authenticated. Old token/v1 Lease headers are forbidden; the new namespace
symbols are required. Frozen main, shard and original sources are not rewritten.

Host/stub tests pass384 checks each under O0, O2/NDEBUG and ASan/UBSan. Recipe tests
pass3 each under normal Python and -O. All14 original rejected exports remain
unchanged; card core and backend have exact reverse checks. Leak checking is
disabled in this executor. The independent pure and original-MIPS suites cover
post-mark write/skip branches, original cancellation and failure atomicity.

Source guard cost is unchanged:210696 bytes across24 code/table/script spans,
plus244 copied main-VM scope bytes, are compared at both notifications while a
candidate is active (and at selection start). The effect resource is separately
checked only while its original ownership is active. This correctness-first
probe is not a controlled performance benchmark. Native outcomes are recorded
separately after execution; host tests alone do not establish menu success.
