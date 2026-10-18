# Selected-actor source boundary

Static reading of the verified UI BOOT; no new runtime observation, RAM read,
state capture or guest execution. This is a narrower source fact, not ordinary
attack admission or a completed action-token implementation.

Primary command 82 dispatches through 80088168 and subtable 80122594.
Subcommand 03 resolves to 80088524. The parameter selects several existing
actor sources. For parameter 00, its unsigned (parameter - 1) check takes the
fallback at 80088728. This reads the existing map byte at
map_base + (cursor_y + signed_scroll_y) * 64 + cursor_x + signed_scroll_x,
using the original 801503D8 cursor/scroll structure and 80152A38 map base.
It writes that byte to selected-actor 8013C13C at 80088770. This confirms an
original map-cursor selection producer, rather than treating a saved actor byte
as current provenance. It does not prove cursor bounds or that the map cell
represents a currently eligible player unit; those are caller responsibilities.

Other subcommand-03 parameters take different branches. For example 01 and 02
copy 8013BFFC and 8013BFFD respectively. An ordinary action origin cannot accept
all calls to this handler as fresh player selection. The raw occurrence of
82/03/00 in a script also does not prove that instruction is reachable or is
followed by the relevant unit menu.

The movement-origin producer 8008FF44 independently reads selected-actor from
8013C13C and the unit-array base from 8013BD28. At 800900F8..80090134 it copies
that record's first two bytes into 8013BFA4/BFA5. It has no independent owner
identity attached to that coordinate pair. Matching coordinates at a later
attack therefore cannot by itself authenticate an unmoved current selection.

Remaining integration: qualify one normal cursor-select-to-menu path, bind its
actor and a host action generation, preserve/invalidate that token through
movement/cancel/spirit/other-unit/menu exits, then consume it at the already
qualified attack entry. Unknown paths must not inherit the previous token.
The existing fixed-fixture receipt remains required until that implementation
and source qualification are complete. No new license grant.

## SFC movement consumer, separate from PS1 ownership

The SFC ordinary-weapon filter at 009860 loads packed origin coordinates 0E88
and compares them with 0E8A. Equality branches directly to the subsequent
ordinary-target filter. Unequal coordinates allow only the existing attribute
exception `(attributes & 00C8) == 0088` or upper range 1 before that filter.
Thus this consumer does not independently consult a historical-moved boolean.
The source initialization at 0090A5/0090A8 writes the same result into both
coordinate fields; later movement paths include writes to 0E8A. These static
facts do not alone prove all original move-return/cancel UI behavior.

Do not silently turn a proposed host action token into a new SFC rule that
forbids every move-return-to-origin history. Its first purpose is to prove
ownership and lifetime of the genuine origin/current coordinates. Existing
uncertain paths remain unsupported pending source proof; no balance change or
bug-reproduction decision is made by this note.
