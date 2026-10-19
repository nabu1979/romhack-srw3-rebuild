# Scene 9 event 11 first-entry return

Private authored static source verification. No new license grant.

The authenticated UI disc's THIRD/3_SCE.BIN has SHA-256
64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5.
Its ISO extent is 232093, 684344 bytes. Scene 9 occupies file offsets
0x15850..0x1824c (10748 bytes). The self-relative event 11 entry is scene+0x14ae.
At the BOOT's initial scene base 0x8019141c this is 0x801928ca.

Original E8/FF0B at 0x8001700c selects that event through 0x800697bc.
E8/FFF5 at 0x8001700f pushes return 0x80017012 onto the original VM stack,
clears flags 0xf00, and transfers to the selected event. Its first command is
E7/03. The actual original handler 0x800c21a4 saves the current operand
0x801928cb as the event continuation, sets flag 0x100, pops/clears the stack
entry and returns to 0x80017012. Thus this first invocation does not run the
remaining conditional event body. A later invocation resumes differently and
is outside this finite contract. It must not receive the same admission.

Three tests pass under normal Python and Python-O. These cover original
selector/entry facts, the full original dispatch abstract evaluation, and
concrete original MIPS selection/push/yield with four synthetic stack depths.
Only synthetic memory and authenticated disc/BOOT source are read. There is no
saved-state input, runtime capture, game execution, or battle authority here.
The model's initial scene-base assumption must be checked by any runtime
consumer; this report does not prove a current loaded scene from BOOT defaults.

The loader at 0x800b2198 selects file 14. The UI input modifies a downstream
loader branch at 0x80059044 to 0x8015daac. This report does not newly certify that
patched loader or execute it. It verifies source contents and the conditional
loaded-scene contract. Runtime integration still needs exact loaded-source and
caller/stack/scene checks; no arbitrary scenario or callback is authorized.

Run python3 -B public/sfc-scenario9-event11-source/test_source.py and repeat
with -O. The resource is read in memory through ISO structure and sector checks;
no resource bytes, game assets or original code are included in this package.
