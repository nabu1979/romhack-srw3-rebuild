# Reusable fixed-profile owner with boot-lifetime RNG

2026-10-18. Independent private prototype; `runtime_connected == false`.
No frozen source, generated source, runtime hook, original save, original binary,
card format or snapshot/rewind block was changed. No game was executed. New
files grant no new license; existing dependency and included-test notices remain.

## Implemented result

`Owner` privately owns exactly one noncopyable `card_rng::Session`. Its public
session view is const; a second Owner cannot borrow or mutate that same Session.
Each exchange uses a fresh **transient** legacy `State` copied from the current
Session ring. The transient before/candidate rings are validation material,
not independent lifetime RNG authorities.

The unchanged `sfc-owned-trial` implementation still enforces its exact fixed
profile: enemy slot62/robot224/pilot322/weapon825/slot1 against slot7/robot211/
pilot170/weapon784/slot2; fixed HP800/900 and EN91/80, levels4/2, morale100,
selected mounts, resources, map conditions, descriptor buffers, caller frames,
ordered publication and original nonlethal commit endpoint. Its own ticket1,
stage0 admission and stage9 terminal conditions are unchanged.

A new outer lifetime surrounds that implementation:

1. **Boot:** explicitly authenticate SFC and PS1 BOOT sources and start the
   existing candidate boot lifecycle once. This is the only I/O/entropy path.
2. **Prepare:** require idle, exact current static PS1 spans, supported caller
   RA80093528 and original strict admission. Calculate both directions on a
   local ring; Session remains unchanged. A successful admission advances the
   monotonic outer transaction epoch and operation serial.
3. **E0/B0/P0/E1/B1/P1:** delegate unchanged guards at each step. Every hook also
   rechecks the exact old bridge static-source spans and expected Session ring.
   P0 publishes the complete pair's candidate RNG once. P1 cannot draw or write
   the Session ring. A rejected operation changes neither owner, Session, output,
   guest RAM nor GPR.
4. **Original commit entry/tail:** preserve the complete frozen proof. Invalid
   or interrupted commit stays active. Only successful `commit_finish` with
   stage9/idle and matching committed ring retires the transient transaction.
5. A subsequent **independently valid** encounter can prepare from that same
   now-advanced Session. The outer epoch separates its internally reused legacy
   ticket1 from the previous transaction. No one-/two-exchange count limit is
   added to this lifetime.

The test runs two sequential transactions and then a third after ordinary-card
operations, for four explicit boot seeds. Each second/third input is a fresh
synthetic encounter satisfying the original fixed HP/context. The first
encounter's post-commit mutated RAM remains rejected where it violates those
same guards. The owner never restores HP or rewrites RAM to make readmission
pass. This demonstrates reusable transaction lifetime; it does **not** establish
that a real campaign reaches another supported encounter, general actor support,
new damage rules or a playable fallback policy.

## Source authentication and retained guards

`authenticate_profile` requires both complete source identities before building
private trusted inputs:

- SFC: 1,572,864 bytes, SHA-256
  `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`.
- PS1 BOOT: SHA-256
  `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`,
  authenticated load base80010000.

It calls the existing verified SFC decoder, extracts the same capability and
weapon-attribute fields as the old bridge, and independently authenticates the
boot-seed tables through `sfc-card-rng-lifecycle`. The profile privately retains
its own BOOT copy. No unverified synthetic Source can enter the production API.
Source failure leaves the destination profile unchanged.

The static span list in `reusable_owner.cpp` matches
`../sfc-owned-trial/runtime_bridge.cpp` exactly and is checked before every
legacy hook, not just admission. In addition, prepare moves the already required
fixed caller-RA check earlier, before publication. No existing actor, source,
resource, prepared-buffer, nonlethal, caller or tail guard is relaxed.

This is a pure owner, not a replacement backend gate. A later bridge must retain
all existing CPU/store-callback, native-range, interpreter-overlap, DMA/render,
exception, PGXP/COSIM, overlay, reentrancy and snapshot-block checks. Those are
not silently treated as proven by passing this module's `Memory` and GPR input.

## Capabilities and failure atomicity

Every ephemeral `Ticket` binds:

- Owner identity (native address, never serialized)
- durable boot reservation generation
- monotonic transaction epoch
- progress generation
- monotonic operation serial
- operation kind (exchange or card lease)

The Owner and Session cannot be copied/moved. Tickets must not outlive their
Owner. This is a serialized emulation-thread contract, not a thread-safe or
cross-process capability system. Epoch/progress/serial are distinct from boot
generation and from legacy ticket1. Private counters cannot be reset by loading
a card; exhaustion is checked before granting an operation.

Publication preparation and host acceptance are deliberately one method.
`publish` calls the original late RAM/GPR/source checks on the **current** input,
then makes only fixed-size assignments. There is no exported stale prepared
publication handle to accept after guest data changes. It returns the same
checked flags/address/damage for a future bridge's prescribed stores.

Actual guest stores are outside this pure operation. A runtime bridge must
preflight its store path, hold the existing nonreentrant host exclusion scope,
and publish guest result/GPR/owner in one non-yielding interval with no fallible
callback after the first mutation. These tests do not establish whole-runtime
atomicity, roll back already executed guest effects, or authorize snapshot use.

## Ordinary cards, cancellation, and progress generation

`cancel_idle` is a no-op only in idle. It cannot abandon a prepared/published
exchange or repair an invalid guest commit.

For card operations:

1. Call `begin_card` **before** the guest operation, while exchange-idle. It
   checks the operation tag and counter capacity, captures the unchanged ring,
   and grants a card lease. New admissions and a second card lease are blocked.
2. Execute the actual independently verified guest operation. This module does
   no card I/O and knows no filenames, sectors or numbered save slots.
3. Call `finish_card(ticket, success)` only when the caller has the real outcome.
   Failed/cancelled operations leave progress generation unchanged. Successful
   load/import/rebind/new-campaign increments progress generation; save/cancel
   never does. The lease is cleared, while ring/pointer and boot generation
   remain unchanged. No entropy, initialization, warmup or extra draw occurs.

The boolean `success` is explicitly caller evidence, not a discovered or trusted
guest-load proof. The reservation prevents a late overflow/error after guest
progress has already changed. A token from an older lease or encounter is rejected
while a new lease is active. The API cannot recover a guest operation that never
returns to a verified outcome boundary; it stays reserved rather than guessing.

The fixed nonlethal adapter has no retired-actor registry. A broader product
owner must additionally discard/rebind campaign-derived caches at successful
progress replacement, preserve monotonic host generations, and preserve the
same Session RNG. Do not import the native lethal trial's count limits or
fixed retired-actor assumptions as product policy.

## Concrete future connection points and missing evidence

No runtime connection is made by this directory.

- **Cold boot:** source `psxrecomp/runtime/src/main.cpp` resolves/reapplies the
  card root at18368–18393 and19863–19870, begins `session_reboot` at19884, and
  calls `memcard_init_slots` at20413–20421. The reviewed main scheduler entry is
  `psx_scheduler_run` at21383. A dedicated product boot path must construct and
  start one Owner after stable writable-root/source resolution and before guest
  execution. It must explicitly distinguish genuine boot/rematch from ordinary
  game load; the latter must not reconstruct this Owner. The candidate next-seed
  policy remains an explicit product choice, not adopted by this wrapper.
- **Battle adapter:** the existing C ABI sites are admission8009426C,
  evasion8009461C, barrier80094D38, publication80095194, original commit
  entry800957A8 and normal tail80095DA4. A new bridge can route these through this
  owner while retaining all existing backend checks and original guest writes.
  Do not edit the old single-use trial in place or relabel it as product support.
- **Game load:** no exact PS1 logical card-load start/success/cancel hook has yet
  been verified. Generic SIO sector reads/writes cannot stand in for those
  boundaries. A future title adapter must identify them statically, verify no
  live transaction remains, and account for game-derived caches before invoking
  the card lease API. No new dynamic observer is needed or added here.
- **Save-menu return:** original nonlethal commit tail retirement is not proof
  of outer VM/map return, a free-control menu or a machine snapshot-safe point.
  Existing combined trial ends at another enemy battle prompt. Its unsupported
  next encounter cannot be made valid by merely clearing stage9. A playable
  supported route back to the proven map save remains to be qualified.
- **Unknown encounter:** all profile/source/context failures are explicit
  errors, with no automatic PS1 arithmetic path. A future broader owner needs
  separately proven encounter coverage or an honest supported-scope boundary.

Normal game cards remain unchanged. Whole-machine snapshot/rewind blocks remain
in place, and their unfinished full-device restoration is not introduced as an
extra prerequisite to ordinary campaign saving.

## Tests and limits

`sh run_tests.sh [owned.sfc] [SLPS_025.30]` checks dependency hashes and runs
O0, O2/NDEBUG and ASan+UBSan builds. It includes the frozen self-authored test
fixture/regression source through a renamed main, rather than changing that
file. Static spans come only from private authenticated BOOT input at test time;
no original bytes or table values are embedded in new public files.

New checks compare all mutable semantic fields through explicit comparisons,
including raw sample arrays, every packet result field, commit proof, token and
Session fields. No new comparison relies on native padding or raw struct memcmp.
The unchanged upstream regression still contains its historical memcmp helper;
its results are reported separately.

Coverage includes sequential same-Session transactions, full pair RNG commit
once, P1/tail invariance, preserved post-commit HP rejection, every static-source
hook, current actor/prepared/caller drift, interrupted and invalid commit,
wrong-order/duplicate/stale/cross-owner capabilities (matching scalar counters),
card leases blocking admission, stale card tickets during another active lease,
load/cancel/save RNG invariance, progress changes only on successful replacement,
source authentication failures, unstarted operation, and boot-once behavior.
The checked counter increment primitive tests MAX rejection and unchanged output;
reaching a private live Owner counter after 2^64 operations is not simulated.

Boot setup uses the already tested POSIX candidate with deterministic injected
entropy and fresh disposable `.build` directories; all exchange/card tests then
use pure host state and synthetic RAM/GPR. No real card contents, game runtime,
new guest logger, actual ARM/BE execution or hardware power-loss behavior was
exercised. Independent read-only review found no production must-fix within this
scope; its suggested capability/source test additions were included.
