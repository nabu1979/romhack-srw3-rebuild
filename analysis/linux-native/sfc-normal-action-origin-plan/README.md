# Ordinary-play action-origin boundary

2026-10-18. Static source review of the verified UI-integrated input. This
new authored plan contains no game data or captured guest-state values. No
runtime interception, logging, guard relaxation or production activation is
implemented here. Existing fixture trials remain valid only in their stated
scope.

## Newly closed control-flow facts

The original primary dispatch table at 8011DC08 selects 8008FF00 for command
88. That routine dispatches its subcommand through 80122718. Subcommand 00
therefore reaches 8008FF44, including the already established selected-actor
coordinate copy at 800900F8..80090134. Subcommand 08 reaches 80093100,
including the coordinate-restoration consumer at 800933B8..800933E8.

The first menu's index 1 edge (111B3) reaches 111EB, which calls 11A8C at
111F1. That routine performs 88/00 and 88/01, calls the cursor-input routine
119C0, and branches on its result. Its cursor-result index 1 branch runs 88/02 and
88/03 before the movement-execution helper 11ACA. Its caller-result index 1
edge (111F7) continues at 111F9, performs 88/0A with parameter 11, and reaches
the second menu at 11204. Caller-result index 0 instead returns to 1119C.

The second menu's index 0 edge reaches 1122D, whose prefix performs 88/08
and 88/0A with parameter 10. Thus this prefix executes the restoration
subcommand, rather than proving nonmovement merely by comparing coordinates.
The first and second menu index 2 edges reach 1136A and 11282 respectively;
both call the same attack routine 11BA5 with distinct return sites 11375 and
1128D. The branch order alone is no longer the only evidence connecting the
second menu to movement processing, but neither return address is accepted
as a complete action-origin proof.

## Required closure before ordinary-play admission

- Establish all entries into the first menu and the selected-actor owner at
  each entry. Returning from movement cancellation, spirit use, carrier,
  transformation or a different unit must not reuse another action's token.
- Prove the movement helper's successful completion and cancellation paths,
  including original state-changing writers and asynchronous completion.
  Merely reaching 88/03 is insufficient: it includes eligibility checks.
- Bind the source-qualified menu lifecycle to a host-owned generation and
  selected actor identity. Reset, load, scenario change and unsupported
  actions invalidate the token. A previously saved coordinate pair cannot
  mint a token.
- Establish whether a move-and-return-to-origin action counts as moved under
  SFC weapon rules, rather than assuming coordinate equality is enough.
- Keep the existing narrow rifle fixture receipt until these obligations
  are implemented and tested. No failed admission falls through to PS1
  calculations after an SFC exchange has begun.

The next implementation candidate is a functional action transaction that
starts on an authenticated unit-menu entry, records original movement
completion/cancellation, and is consumed by attack admission. This is not
an observational trace, and is not yet implemented or authorized as a new
runtime diagnostic.
