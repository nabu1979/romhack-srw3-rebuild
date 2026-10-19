# Completed-drain adapter: independent source review

2026-10-19 UTC. This review covers the authored HP-drain core, adapter,
preparation transform, prepared-v2 source and host-test sources. It makes no
native activation or live performance claim. The earlier audit and admission
addendum remain unchanged. No game source body or asset bytes are reproduced.

## Disposition

No remaining concrete source-level blocker was found for the narrow fixed
profile after the v2 owner-failure correction. This is a source-review result,
not permission to activate the feature, and not proof of full guest-state or
timing equivalence.

The first draft treated failed installed-owner health, lost host activity or
changed RAM as an ordinary decline whenever no replay was currently armed.
That conflated unsupported drain eligibility with invalidation of scripts
already installed by the semantic owner. V2 separates those cases and stops
on recognized owner/binding failure before replay and after completion too.
Wrong caller and initial unsupported drain state can retain the original
continuation; a mismatch during an armed batch stops.

## Confirmed implementation properties

- Admission requires the actual completed drain return, original caller link,
  ordinary slot-5 frame, active installed timeline/battle owner, current source
  health and current ordinary-memory conditions.
- The first admitted completed call has queue 244 or 268 and display HP 819
  on the right or 711 on the left, respectively. This is the first real drain
  of the source-qualified 325/357 publication, not an arbitrary suffix.
- Relevant P values are masked 4/6. Alternate descriptors, healing, nonzero EN
  queues, incomplete publication, wrong totals/remainders and live or pending
  private ID8 work are excluded. Both normal descriptor HP/max/EN and pending
  fields are checked.
- After admission, the core compares the complete recorded view against the
  exact next recurrence result. It changes only its host expectation. Original
  guest instructions perform every queue and display-HP write. The fixed
  profile has no subtraction underflow or clamp ambiguity.
- The bound is 20 additional calls per side, 40 total. Queue zero completes a
  batch; a later refill of an already-completed side stops. A new host timeline
  discards old replay bookkeeping through the existing synchronization route.
- The original JR charge, RA latch, delay slot and flush precede target
  selection. One selected local target is passed to the original IRQ check
  and used for the CPS continuation. No later condition check can choose a
  different return target after that IRQ boundary.
- Replay targets the original caller JAL at CC7C4. The original dispatch table
  already maps that PC to CC748, and CC748's continuation switch admits it.
  Its original JAL assigns the original return link and retains its delay,
  charge, flush and IRQ boundary. The whole scene callback is not repeated.
- The six ordinary-word preflights cover all possible queue and normal
  descriptor HP/EN stores. Exact halfword-writer identity is separately bound.
- The adapter performs no guest write or guest call, preserves errno, and
  reports only aggregate host counts at the existing terminal notification.

An independent read-only inverse check recovered the unchanged original
shard156 and the unchanged prior palette/voice adapter. All prepared-v2 output
hashes and protected-input hashes matched at review time.

## Host-test scope

The current recorded result is 86 isolated cases at O0, O2 and ASan+UBSan.
The inspected test includes the actual authored core and adapter, a privately
extracted original CC7C4 JAL, and the prepared D0DA8 return block. It checks
ordinary declines, source-qualified admission, both fixed bounds, 34 address
perturbations before and during replay, selected owner failures, restore reset,
unfinished terminal failure, refill failure, errno/CPU/RAM nonmutation by the
adapter, selected IRQ target and return-block slice rejection.

The repeated batch in this adapter test uses a small synthetic consume model;
it does not execute the original drain body between all selector calls. The
separate original-leaf test executes the original body and compares synthetic
RAM/GPR outcomes, including 568 simulated IRQ-boundary escapes. The two suites
provide compositional host evidence. They must not be described as one
integrated original-leaf-plus-selector IRQ/device execution.

The original-leaf reference model's initially unsigned healing comparison was
corrected to the original signed maximum-minus-HP comparison. Source inspection
confirms the added HP65535/maximum60000 matrix case; the updated recorded
O0/O2/sanitized results pass with 76,108 completed calls, 34 full-RAM finite
drain comparisons and 568 interrupted RAM/GPR comparisons.

Further limits:

- Adapter-test IRQ hooks record a target and may long-jump or change a host
  condition. They do not run guest interrupt handlers or restore a real guest
  exception context. The selected target is deliberately not recomputed after
  the hook.
- Synthetic CPU state omits the real cycle/interlock/load-delay/defer state.
  Retained call sites and counters do not prove device timing equivalence.
- The 34 perturbations are selected memory addresses, not exhaustive testing
  of every scalar gate, all pending slots, both sides and every invalid value.
- Runtime source health and ordinary-memory helpers are stubs in the adapter
  test. Their implementation remains covered by the existing source contracts
  and separate tests, rather than by those 86 cases.
- A source-inferred nonwriting callback closure remains necessary even with
  exact after-call snapshots. Detecting a changed value after a drain cannot
  retroactively make an unqualified mid-call callback safe.

No additional mandatory test defect was identified for the stated bounded
source-review handoff. Any native validation still needs its separately
authorized admission, build/link identity and runtime observation plan.

## Preserved semantic limits

The ordinary frame walker and task/VM work do not run again merely because
the completed drain returns through CC7C4. The existing qualified IRQ/device
path remains active. After the batch, original CFAF8 and the remaining scene
tail run once. Intermediate displayed values and ordinary-frame scheduling
opportunities are compressed. The supported claim is fixed publication
endpoints and retained wait/cleanup/commit ownership, not identical frames,
device state, audio history, random reseeding or every guest byte at every
instant.

## Review identities

- Prepared-v2 manifest SHA-256:
  `a22d669d8e9289e43e28bb691647a51fcb652e84e819b995a00fac4a77803473`
- Core SHA-256:
  `0c6e1d192181f7a9f9d3120e2762b87cb6c2f4cbfc1fb357cd50e3179ad4a1de`
- Adapter SHA-256:
  `658b7d103f9e4c0f661f60992414961ba0fc69e06d3966bef1554c2b0a40df94`
- Preparation transform SHA-256:
  `24337e61d6352f6adda469283cec67579856964038fd71eec0e2ad8eda12631c`
- Adapter test SHA-256:
  `cfdbf09a71b8facab3b5b2d04383d61192ac08e804938b17c474dfdfffefaf0e`

Source anchors: original shard155 CC748/CC7C4; original dispatch CC7C4 entry;
original shard156 D0B98/D0DA8; current plain-word helper; prior palette/voice
adapter health and timeline synchronization; authored drain core, adapter,
prepare transform, adapter test and test-preparation script. See the adjacent
audit and admission addendum for the original publisher/retirement/alias and
callback qualification evidence.
