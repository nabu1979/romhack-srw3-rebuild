# Ordinary target cursor and response source contract

Private authored review; no new license grant. Read-only original source, no
saved-game input, game execution, runtime logging or extracted resource output.

## Finite cursor route

119C0 logical 1 takes field119C3 to119C5. 85/03/01 context0 then enters119F2.
The original wait, 84/00 and 52 input dispatch remain unchanged. Cardinal and
diagonal choices use 84/01; the actual speed helper is 13A15, not13A14.
84/02/04/04 advances the original operand once before returning6002, so its
complete command has four bytes. 84/03 can return0 while interpolation remains
pending; 6001 finishes this step and the original jump returns to119C0.
Confirm returns logical1 from11A7B; cancel returns0 from11A7E. Other logical
results are distinct original routes and are outside the initial token domain.

84/00..03 dispatch through801225AC to8881C,88870,889A8,889E0.
Their only direct callee is76940, which itself has no calls. The reviewed writes
are to the cursor/scroll struct801503D8, the original operand pointer8013BF78,
the CPU stack, and display words8013C074/C078. They do not call actor movement
900E0, write actor metadata or invoke the main VM. These locations must not
alias the actor/map storage. Cursor movement is not unit movement.

## Mount and response writers

89/02 (93BC4) reads menu state through8013C0B8, menu indexC12C, page entries
801575A0, mapped rows80156168 and list root8013BD74. The selected halfword
index is `(page-1)*state[4]*state[5] + mapped_row`; its value shifted right one
is written to C0AC+parameter. Parameter2 is provisional mount at11B4B;
parameter0 is primary mount at11BCC. FC/FD special parameters write C0AD via a
separate path. A visible menu row is insufficient proof of the chosen mount.
The token must preserve the actual writer output and its bounded input identity.

89/03 (93C88..9426C) computes the original default/counter selection. It can
write a secondary actor for a special weapon context, modifies temporary
weapon eligibility, calls original candidate evaluators, writes secondary
mount C0AD and response action C07C. C0AD=FB is a result, not an unconditional
constant. Keep this original computation and manual PS1 response selection.
After its actual return, only explicitly supported actor/mount/action outcomes
may continue the candidate; other outcomes revoke it. This review does not
replace those calculations with a host guess or claim all responses supported.

53/00/0A uses mutable constructor table8015C640[10], initialized to9B248 at
87390..87398. Its actual call/return and table identity must be verified.
The original display helper71720 has a separate text-control dispatcher,
not the main VM table. Its resource/temporary write domain is reviewed
separately and must not be assumed from its function name.

## Root/target distinction and final pending point

11CD0 writes secondary actor via89/01/11. 11CD3 restores selected=root;
the source-qualified MAP_EFF call later returns to11CE6. 11CE9 then selects
secondary. At11D1C, target role results5001/5005/5007 go to11D26;5003 enters
the separate response-menu route11D39. The initial finite root branch is
11D26 (select primary),11D29 result5003,11D33 jump11DC7. The pending confirm
command is52 at11DCA, operand11DCB. It is still before an actual battle.

The original MAP_EFF RAM storage can be reused by later display code (including
compressed glyph output at801C0000). Resource authentication belongs to its
active main call and ends only at the exact original return; pinning the whole
old resource after that return would reject legitimate display work.

Unknown response/menu routes are unsupported experimental admission, not newly
forbidden game rules. A pending trace grants no battle permission; production
battle/restore rejection remains until an independently qualified connection.
A first native functional test can check the bounded menu/pending path while
keeping that rejection. It does not require full campaign mapping or a new
proof of the original graphics scheduler's eventual completion.

## Verification and residual work

1377 checks bind BOOT/shard identities, finite cursor commands/relative fields,
handler/callee identities, cursor writer bases, original menu writer, response
stores, constructor initialization and final role branches. Three tests pass
both normally and with Python -O, including changed handler and branch rejection.
Hashes bind full reviewed function spans; the verifier is not a general MIPS
memory-safety proof. Runtime storage geometry, dynamic menu bounds and display
buffer nonalias checks remain implementation responsibilities. No unknown
callback is accepted merely because one path returned successfully.
