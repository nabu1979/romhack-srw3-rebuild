# Native candidate boot: two cold starts to title

2026-10-18. Private authored validation; no new license grant. This uses the
bounded title-only runtime, not an ordinary-play product or a completed SFC port.

The new Linux x86-64 binary compiled ten translation units and linked 457
objects after excluding all 31 old fixture-host objects. The pinned builder
verified 203 headers, exact main/card-seam transformations, final symbol closure,
and unchanged protected inputs. Build-only evidence intentionally continues to
say game execution was not performed by that builder; the separate validation
here records the subsequent actual runs.

Both cold boots reached the original colored title with PRESS START BUTTON,
confirmed by private screenshots. Each used ordinary logo-dismissal/input,
software rendering, a new empty card directory, no existing card copy, and zero
savestate loads. The same newly created owner-only state root was retained.

- First process: boot generation 1, one OS entropy request.
- Second process: boot generation 2, zero entropy requests.
- Each process: one guest entry, zero battle publications/completions; normal
  exit checked the full SFC ring unchanged and the host idle with empty card and
  battle serials. Source files and the binary were unchanged.
- Each saved 64-byte reservation was decoded by the original candidate codec.
  Preparing from the first record reproduced the entire second encoded record.
  No seed values, raw records, game images, game code or card contents are in this
  repository artifact.

The existing debug server returns a false busy/frozen JSON response for quit:
its handler shuts down and exits before normal response promotion. In both runs
the process exited naturally with status zero and emitted the checked normal-exit
lifecycle. No kill, terminate, timeout recovery or successful quit ACK is claimed.

The copied harness permits only title waits, screenshots, bounded logo dismissal
and quit. It never requests guest memory, register/PC traces, save states, reset,
script injection or battles. Its screenshots are inspected by the operator; an
exit event alone is not treated as proof of title reachability. The record checker
reads only the two newly generated test reservations and the authenticated source.

This is the explicit reserve-warmup-plus-one candidate. It does not claim the
SFC foreground counter's exact power-cycle cadence, real-device filesystem
compatibility, gameplay admission, normal Save/Load connectivity, ARM execution
of this particular new runtime, or a release-ready default. The prior ARM shared
Session/card test is separate. Next work connects the production card boundary
and source-qualified ordinary actions without importing fixture admissions.
