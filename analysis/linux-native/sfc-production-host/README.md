# Production-host routing and connection proposal

Independent private authored prototype; no new license grant. Existing notices
apply only to their original dependency files. `native_ready=false`: this module
has no C ABI runtime glue and is not a product game build. No game is executed,
no real entropy is drawn, and no existing seed/card/save is accessed by its tests.

## Implemented host boundary

`production_host::Host` owns the one production boot Runtime. It exposes only a
const Lifetime view and a borrowing, source-authenticated card core. It never
constructs rifle/saber fixture endpoints, exposes a battle-admission method, or
uses a temporary legacy Session. The card core is a pinned explicit copy into
`production_card_bridge` and the production Lifetime namespace. Its transition
bodies, full-ring checks, source spans, apply versus completion distinction,
write-before-invalidation requirement and exact cancellation logic are unchanged.
`verify_migration.py` verifies the complete two-file delta and exact synthetic
VM test-helper extraction.

Configuration requires all five explicit keys:

- `SRW_SFC_RUNTIME_MODE=ordinary_card_no_battle_v1`
- `SRW_SFC_BOOT_POLICY=reserve_warmup_plus_one_v1`
- `SRW_SFC_STATE_ROOT`: an existing stable absolute private root
- `SRW_SFC_OWNED_ROM`: absolute source path
- `SRW_SFC_OWNED_BOOT`: absolute source path

Optional `SRW_SFC_PROFILE_OUTCOME_AUDIT` accepts only `1`. Unknown or duplicate
`SRW_SFC_` keys reject, including all old profile/test-bootstrap/ring-fixture
selectors even when empty. `PSX_LOAD_SLOT` and `PSX_SRW_VISUAL_` options also
reject. This API has no disabled/unconfigured mode that returns control to a PS1
battle. Other process environment keys are outside this parser; native backend
validation is still required before actual owning operations.

Source paths/root reject relative paths, empty/dot/dot-dot components, embedded
NULs, trailing slashes and excessive length. `prepare` authenticates both exact
full source buffers read-only; it walks every root component using O_NOFOLLOW,
requires current-UID ownership and owner-only root permissions, then allocates
the card core while Lifetime is still unstarted. It opens no seed/lock/pending
file. It creates no directories and never chmods, repairs or guesses a root.
Failure leaves Host empty; failed parse preserves the previous Config.

`start` invokes the frozen durable candidate once. A failure makes this Host
terminal; post-rename uncertainty also poisons its Runtime. Success publishes
only the sole Lifetime and leaves Host booted. `enter_guest_boot` allows one
booted-to-ready transition; later host entry fails before any reset. Card menus
and title VM transitions never call it. All allocations/source/root validation
precede reservation; the successful publication-to-ready path has no fallible
operation. The existing next-boot Linux candidate is still not a product default
or a reconstruction of missing SFC SRAM.

## Explicit routing, without fixture admission

When ready, the enumerated admission/evasion/barrier/publication/producer/commit
hooks return a typed unsupported-battle decision. Test bootstrap and all restore/
reset routes reject. There is no successful owning profile in this stage. The
unconditional original-decision and VM/cleanup notifications are nonowning no-ops;
there is no active battle to finish. Only normal card before/after routes are
eligible to call the migrated card core. Every not-ready route rejects.

These typed results are not yet native enforcement. Future C ABI glue must stop
on every rejection/not-ready result, never translate it to legacy return-zero
fallback. The fixed generated admission hook is at 8009426C; coverage of all
normal-play combat paths outside the existing owned hooks is not proven. A
user-facing ordinary-play build therefore remains unavailable. This does not
prevent a separately bounded title-only integration probe with no gameplay input.

No actor/fixture caches exist in Host. `acknowledge_empty_caches` delegates only
at the card core's valid applied/write stage and exact operation identity. The
card core still holds the lease until source-proven normal map-input completion.
Source/operation failure must stop its future native caller; it does not prove
rollback after progress replacement.

## Tests and read-only build proposal

Run `sh public/sfc-production-host/run_tests.sh`. O0/O2/ASan+UBSan use only injected
entropy and fresh `.build` roots. They authenticate existing sources read-only,
exercise forbidden configurations and source/root failures, preserve Config on
rejection, reject symlink roots, and test cold generations one/two. Synthetic
source-derived VM frames replay ordinary Save, successful SYS load through map
input, and load cancel. No card-sector/file payload is supplied. The full ring
and reservation record remain unchanged through those card operations. Every
known routing enum is tested, including invalid enums and host reentry failure.

`python3 -B public/sfc-production-host/propose_build.py` emits JSON to stdout only.
It validates all 480 base source/object identities and recorded dependencies,
identifies exactly the 31 old host TUs to remove, and preprocesses the seven new
host TUs to prove their header closure excludes v1/v2/fixture adapters. Its main
proposal replaces fixture bootstrap with a once-before-label source/root/start
call and a second every-entry guard before reset. Exact reverse reproduces the
original main bytes; two negative/ordering recipe tests cover altered, duplicate
and already-transformed inputs. No generated game source or binary is written.

`build-proposal.json` names the remaining native glue explicitly. It is not an
executable builder. All old artifacts remain intact. Native library/ABI closure,
backend invariants, global combat-path coverage and actual root-filesystem
behavior are outstanding at the relevant integration stage.

## Minimal title-only probe: missing APIs

A separately reviewed target can stop at normal title display and exit, without
waiting for all normal-play combat or ordinary-card integration proofs:

1. `extern "C" void srw_sfc_production_prepare_and_start(void) noexcept`: snapshot
   actual environment into the strict parser; prepare the exact sources/private
   root and all fallible state; set snapshot/rewind blocks; call Host::start;
   report fixed failure classifications and terminate on error. No fallback seed.
   Real entropy/record creation belong only to the parent-reviewed probe root.
2. `extern "C" void srw_sfc_production_before_guest_reset(void) noexcept`: call
   enter_guest_boot once and terminate before reset on any later entry. Main's
   first hook is outside `session_reboot`; this second hook is inside the label,
   so goto reentry cannot bypass the one-entry check.
3. Implement the still-linked historical rifle ABI as strict unsupported-battle
   and restore/reset failure exports, plus the enumerated nonowning VM notices.
   Remove every old owner/fixture TU from linkage. No selected profile or old
   accepted-PST receipt exists in this target.
4. For the title-only target, an additional exact-reverse recipe can remove the
   four card before/after insertions and their two declarations from shard122.
   This avoids pretending the unimplemented common card backend is ready. It
   permits no card UI operation and claims no production card connection. That
   extra recipe and native export source are not implemented in this stage.
5. Build all new host TUs, main and the title-probe shard122 in a new private
   output; validate actual include/object/library closure and preserve the base.
   Use ordinary title output and existing host lifecycle counts only, then exit.

The full product/card target separately needs common backend and callback
serialization independent of fixture endpoints, production card native wrappers,
and complete battle-start coverage or qualified supported-profile routing.
Neither condition is silently replaced by a successful title probe. No trial
binary is offered for user play or distribution here.
