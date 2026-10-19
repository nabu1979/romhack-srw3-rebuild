# Original Attack-menu availability after movement

Private authored source review and synthetic tests; no new license grant.
No game process, save input, guest logging, admission changes or battle capability.

## Finite source path

The original second-menu setup at 80011815 builds the available-weapon list with
92/00/01, prepares range scratch with 89/00/00, selects the actor through
89/01/00, then filters targets with 92/00/07 before menu construction. The menu
parameter is 1. Callback-table entry 1 at 801227A4 is 80098430 (Attack).

The callback checks the mode record's B6 bit 7, selected actor/map occupancy,
and the available list. Parameter 1 skips the first-menu check of actor word+4
bit 27. It does not bypass the earlier weapon/target filter. Each list entry is
rejected if its working weapon word+50 has bit 12 set or subtype 62/63. With no
remaining entry, Attack is omitted by the original menu builder.

The earlier 8008CC18 filter clears the per-weapon target count. Its branch at
8008CF04..CF78 checks actor word+4 bit 27. If set, a weapon without word+50 bit 10
skips target search, except in command mode 5. This finite second-menu path uses
mode 7. At 8008D674..D6A8, zero targets sets weapon bit 12, which the Attack
callback consumes. This is an original post-move restriction, not a new SFC
rule. A weapon permitted after movement can still have no valid target.

## Bounded original-instruction checks

The existing concrete MIPS evaluator executes authenticated source against new
synthetic RAM. It is unchanged. Three tests run in normal Python and Python -O:

- Complete Attack callback: first/second menu, actor mark, global prohibition,
  weapon exclusion/subtype, empty list, bad occupancy and later legal entry.
  The callback leaves all synthetic RAM unchanged.
- The exact post-move weapon branch for first/last working weapon slots, both
  actor-mark branches and weapon bits 10/12. Evaluation stops before target
  search and makes no claim about the helper's remaining branches.
- Complete target-filter execution with a deliberately empty synthetic range
  grid and a bounded type-2 weapon, followed by the Attack callback. The original
  filter sets bit 12 and the callback rejects; actor records remain unchanged.

The 27 structural/hash checks pin the actual finite script, callback table,
original branch/store instructions, full named functions and evaluator source.
No helper was replaced by an assumed successful result. The empty-grid test does
not establish the cause of any live run. Range/terrain/faction, ammunition,
energy and other availability predicates are not fully proven here.

## Application to the next UI probe

Run007 reached a Wait-only second menu and successfully cancelled. It did not
record which original availability predicate excluded Attack. Its later ability
screen showed short-range weapons and longer-range weapons; icon semantics were
not decoded. Do not weaken the original menu or treat the post-move bit alone as
a failure. Use ordinary map visibility to choose a reachable tile adjacent to a
visible enemy, if one exists, and attempt the original second-menu selection.
If the visible board offers no such tile in the current movement range, a further
ordinary-turn route is a separate scope decision. Stop before battle confirmation.
