# UI loader hook: finite scene-file bypass proof

Private authored static verification; no new license grant.

The UI BOOT entry at 8013C000 copies 1920 source bytes from 8013C080 to
8015D9B4. The test evaluates the original copy loop over synthetic RAM and
checks all copied bytes against the authenticated BOOT source.

The synchronous loader detour 80059044 -> 8015DAAC enters the copied body
corresponding to source 8013C178. It saves temporary registers on the stack,
then enters 8015DB04 (source 8013C1D0). That body only considers file ID 17
for its replacement-index path. Scene loading calls 800B2198 with file ID 14.
For file 14 it returns immediately through the saved continuation and then
8005904C, with the original index-table pointer t0 unchanged.

Six concrete original-instruction cases cover file 14, scene indexes 0/9/255,
and either the -1 or a synthetic non-null table. They restore the stack and
preserved temporary registers, set v0 to the original -1 comparison operand,
and write only their stack frame. No scene data is written by this detour.

This excludes this specific UI hook as a scene-file transformation. It does
not prove that all later game code leaves the entire scene unchanged, identify
the failed source predicate in native run001, or certify the complete disk
loader. The original scene read is called with fp=-1; the direct successful
read path returns rather than entering 80054538 decompression. The loading
success and later in-memory scene identity remain separate runtime conditions.

Tests read the pinned BOOT only, create synthetic memory, and do not attach to
a runtime, read a save, log live values, or grant battle authority. Run the
same test_source.py with Python normal mode and -O.
