# Bounded north-map visibility: run008

Private authored prototype report; no new license grant. Native-ready is false.

The unchanged v7 binary cold-booted once, reserved generation 8 without entropy,
and completed ordinary CONTINUE from a separate copy of the known SYS test card.
Only normal cursor navigation and screenshots followed. The cursor moved north
from the initial allied formation. A first view showed the formation and empty
northern space; a further northern view showed the enemy group.

Together with run007's displayed movement range and weapon list, these images
show a substantial gap between the initial Gundam position and the visible
northern enemies. They do not establish a reachable adjacent enemy in this
player turn. Exact distance is not asserted because the upper map boundary and
scroll clamping have not been independently measured. No alternate direction or
all-unit route was exhaustively searched. Ordinary Wait/end-turn progression
may be needed; its token invalidation and enemy-phase battle boundaries must be
qualified before extending the bounded probe. The original menu is not changed.

No unit was selected, moved or ordered to Wait in run008. No turn was ended, no
Save/PST/battle was used, and no candidate was created. The game exited 0 with
ordinary-load and process-exit ring equality, zero publications/completions, and
unchanged source inputs/source cards. The harness returned 1 solely because its
confirmation-pending goal was not attempted or reached. Its quit request returned
busy/frozen; the expected process-exit events and actual exit 0 are recorded.

Private normal UI images and control/result records are preserved. This report
contains no copied game/save bytes or seed values. It is not a controlled
performance measurement or general normal-play acceptance.
