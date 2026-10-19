# Ordinary movement and cancellation: run007

Private prototype report; no new license grant. Native-ready remains false.

The v7 executable passed the four-TU build, 460-object link and source readback.
It uses the source-qualified post-movement mark from the original handler,
synchronizing the exact actor-record changes with the movement lease. Frozen
v4-v6 and their rejected runs are preserved.

Cold boot reserved generation 7 in the same test root, without an entropy
request. Ordinary CONTINUE completed using a separate copy of the existing SYS
test card. Normal UI selected Gundam, Move, then a tile five spaces upward inside
the displayed movement range. Movement completed and the original second menu
appeared. It contained only Wait; Attack and the weapon/confirmation pending
stages were not reached. Wait was not selected and no battle was confirmed.

Cross cancelled the move and restored the first menu. The subsequent map image
shows the selected unit back in its original position relative to nearby allied
units and terrain, with a changed camera offset. This is a visual comparison,
not a newly captured guest-coordinate comparison. The ability screen after
cancellation showed full EN. No matching pre-movement numeric observation was
made, so exact before/after EN equality is not claimed. The original weapon list
was inspected through the normal ability UI; no availability branch or icon
meaning is inferred from it. Closing the ability UI returned to the map.

The process exited with code 0, no runtime rejection, two candidates created and
two discarded, and no SFC publication or completed battle. Full ring equality
checks passed at ordinary load, candidate events and process exit. The harness
returned 1 solely because its stricter confirmation-pending goal was not reached.
Its quit request reported busy/frozen, but the process terminated with both
expected process-exit host events and exit 0. This is limited movement/cancel
success, not a successful complete attack probe.

The run supports the practical effect of the post-mark correction: the former
movement-confirmation rejection was passed and the second menu and cancellation
worked. It does not locate the exact old rejecting guest command, validate every
movement route, or supply battle authority. Original PS1 movement and costs remain
in place. Original source files and source cards are unchanged. No PST, ordinary
Save, guest-value logging, seed values or battle confirmation was used.

Source checking still compares 210696 bytes over 24 pinned spans, plus 244 scope
bytes, at applicable callbacks. No concurrent visual game was recorded, but this
interactive run is not a controlled performance comparison. Controls, images and
complete results remain private. The v5, v6 and v7 builds are retained in separate
workspace-local archives; all 29 files per archive were read back against their
manifests, including each executable. Temporary originals also remain available.

## Remaining bounded question

The original Attack capability callback at 80098430 distinguishes the first and
second menus. The second-menu parameter skips its first-menu post-action-bit
check. Consequently the post-movement mark alone does not establish why Attack
was absent. The remaining global/map/list predicates need source-based narrowing;
this run does not record which of those original predicates rejected Attack.
