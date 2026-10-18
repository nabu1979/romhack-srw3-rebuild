# Source-bound idle-wait candidate (not implemented)

## Proven local loop shape

The current generated shard172 contains PsyQ VSync entry800FCE70 and v_wait
entry800FCFE8. A0 is the target counter. v_wait initializes a positive timeout
at SP+10 and reads RAM VSync counter80125550. The repeating body is:

- 800FD010..800FD02C: load timeout, subtract one, store the same stack word,
  reload it, compare to -1, then branch to800FD058 or the real timeout path.
- 800FD058..800FD06C: read RAM VSync count, compare to A0, then branch back
  to800FD010 while count is less than target, otherwise exit at800FD070.

At the 800FD010 interrupt-check boundary, V0 is the comparison result1 and
other GPRs remain invariant during a stable wait. The one stack timeout word
is the progressing state. The existing idle_skip store-counter extension has
the matching model; its base no-store mode alone cannot compress this loop.
GPUSTAT/Timer1 loops elsewhere in VSync access MMIO and are excluded.

## Required gates before any implementation

- Feature lease active, exact supported software profile, current timeline.
- Exact original wait-body identity and original native code qualification,
  checked before each actual compression, not merely at a prior VBlank.
- Only audited anchor800FD010 with internal edge800FD058. No general enabling
  of other idle sites just because the battle is hidden.
- Existing no-MMIO, one-word same-address decrement, stable whole-loop quantum,
  invariant GPR/HI/LO, and finite positive timeout conditions remain mandatory.
- Advance only whole proven loop iterations toward the next internal device
  deadline, ending before it for this two-edge loop. Replay original device
  advancement and interrupt checks; retain real timeout/exit branches.
- Use the mask-blind internal deadline, not the existing idle detector's
  observable-IRQ deadline. The latter can cross masked DMA activity, which may
  change the RAM counter, stack, or code even when no IRQ becomes deliverable.
  Account for device-service lag before calculating the remaining distance.
- Reject a pending hardware or software IRQ, deferred cooperative switch,
  exception, precise execution, speculative replay, or netplay/self-check.
  The existing slow idle call site checks hardware IRQ pending but does not
  independently exclude software IRQ pending; the dedicated path must do so.
- Entry/exit/cancel/restore reset only host detector state and restore any
  prior user configuration. No stale detector evidence reaches the next battle.
- All original notification/guest code remains present. No script frame-counter
  writes, result substitution, SPU/CD resets, or RNG changes are introduced.

Pure fake-device loop equivalence tests and both real no-square/square comparisons
would still be necessary. These source conditions do not establish performance
or full-title equivalence. The parent is testing a fully optimized v6 build
before deciding whether this more intrusive optimization is needed.
