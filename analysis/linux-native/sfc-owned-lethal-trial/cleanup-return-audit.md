# Normal-script return and death cleanup: static evidence

## Result and boundary

The copied title hook at `8015DD00` is identified, and the approved existing
normal Linux save contains the exact expected bytes. Its interpreter fallback
is an intentional part of the existing backend. It is not an unknown native
function and does not require a new user authorization. The connection contract
must state the hash-limited interpreted interval rather than assert an all-native
return path.

This closes copied-code provenance and the fallback routing. Exclusive
interpreter execution additionally requires the overlay-loader gate below. It
does **not** prove that a future killed battle finishes its outcome-specific
scripts or that normal UI play reaches another eligible battle. Those are
separate gates.

## Existing-state evidence, without loading a game

The existing `private/run014/saves/openbios/state_8013C000_slot07.pst` is the
normal Linux slot pinned by `sfc-owned-fixtures/run_native_trial.py`. SHA-256:

`e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421`

`verify_saved_cleanup.py` reads its nine little-endian header words and 19
framed sections according to `runtime/include/boot_state.h`. Each section has
`u32 tag, u32 flags, u64 stored_length`; flag1 is `u32 raw_length` followed by
zlib. CPU wire is524 bytes; RAM is2097152 bytes. This is a file decoder only:
no runtime restore, CPU execution, state capture or state rewrite occurs.

The pinned v9 state establishes:

- RAM `8015D9B4` for1920 bytes equals BOOT file offset`12C880` exactly.
  SHA-256 `9a964ed5d91c2c0caabd509897135b154c899f1b7b9846a96f004549ce3b9039`.
  The helper is1832 bytes followed by88 zero bytes.
- RAM `[8015DD00,8015DDF4)` equals BOOT carrier offset`12CBCC` for244 bytes.
  SHA-256 `442b82374b5956e778449c48f2d6b8e4c8ecfdaa34cc447c62ccd2508b847cad`.
- The subdispatcher, HP branch, removal scan, VM return handler, battle cleanup
  script and common death script are unchanged from the pinned BOOT.
- The saved VM operand is`80011D56`, depth6, with return stack
  `80010E06, 800170A9, 8001716E, 80191638, 80017276, 800173B1`.
  Thus`800173B1` is supported as this existing context's outer return candidate.
  It is not evidence that any subsequent death actually reaches it.

Full hashes/section lengths, without copied game bytes, are in
`saved-cleanup-evidence.json`. The decoder rehashes inputs before returning.

## Copied helper provenance

The UI title/cache modification's source is the existing
`nabu1979/romhack-srw3-rebuild` repository:

- `analysis/ps1-ui/episode-title/index-cache-native/native_cache.py`, blob
  `ef523789e5be95ac315a0c068f874e0abbd5d83b`, `scope_entry` definition.
- The same directory's`build_native_cache.py`, blob
  `bdb21aa2fe6401412ba435b65b01e9004279bca5`.
- `analysis/ps1-ui/episode-title/native-title-cache-integration/build_integration.py`,
  blob`433da2b5a2eb1047af8c02da216f7cc002d2ba4e`.

The BOOT entry carrier copies the existing helper from`8013C080` to`8015D9B4`;
the integration builder preserves the existing last1920 carrier bytes. The
scope hook saves/restores`t6,t7,t8,t9,v1` and24 stack bytes, preserves RA, has
only forward branches, no RNG calls and no indirect exit. It tail-jumps to
`80069D38`, incrementing the VM pointer exactly once in the delay slot.

The scope checks are for VM opcode addresses`80010BE9` and`80010C77`.
Immediate post-commit opcode`80011EF0` therefore takes the no-cache-write path.
The later common death script can enter`80010BE9`; do not extend this local
fact into a false whole-cleanup cache-RAM immutability requirement.

## Dispatch ownership

1. Generated shard122's`80069D30` block, including its overlapping enclosing
   body, executes the original delay-slot byte load and CPS-returns with
   PC`8015DD00`.
2. The generated table has no`8015DD00` entry; its maximum indexed PC is
   `8013C7A8`. A fictitious generated native range at`8015DD00` is invalid.
3. The existing OpenBIOS dispatch miss reaches`dirty_ram_dispatch`. It tries
   `overlay_loader_dispatch` before the live-RAM interpreter. If no overlay
   claims the PC, that interpreter executes this already-copied title hook.
4. Its tail target`80069D38` returns to outer dispatch. The exact generated
   continuation is selected when the unchanged-text/native-safety guards hold.

**Qualification of the initial finding:** no generated row plus copied-byte
equality does not establish exclusive interpretation. Normal`game.toml` enables
`overlay_cache`; a dedicated trial must prove the loader inactive/no applicable
candidate or pin the selected overlay implementation. No static-overlay
dispatch definition was found in the normal build flags. The existing bridge's
no-overlay callback/build conditions must not be silently treated as proof of
every loader state.

The existing sources provide a narrow dedicated-profile solution:

- Pass a separate copied profile with the existing`--game` option. Set
  `[runtime] overlay_cache=false`; omit or empty`overlay_autocompile_cmd` and
  `overlay_autocompile_cmd_tcc` (configuration parsing at
  `recompiler/src/config_loader.cpp:519..520,560..568`). Do not edit the normal
  package profile.
- `runtime/src/main.cpp:18030` only schedules the loader initialization when
  the overlay-cache setting is enabled. Its deferred initialization branch also
  owns capture and auto-compile configuration. The startup worker is joined
  before guest boot at`19729..19742`.
- Put the dedicated trial binary in its own directory with a new empty`cache`
  subdirectory. The actual path is`exe_dir/cache` (`main.cpp:18458`), so isolated
  HOME/XDG variables alone would not prove cache isolation. Empty cache is
  supplementary; the disabled loader is the ownership gate.
- At admission and cleanup guards, call the existing read-only
  `overlay_loader_get_status` (`include/overlay_loader.h:138`, implementation
  `src/overlay_loader.c:5184..5203`) and require active0/registered0. Require
  `overlay_loader_native_nesting` depth0/in-progress0, as well as the existing
  null overlay-flush callback and no-overlay-DLL build condition. Reject
  `PSX_HAS_OVERLAY_DISPATCH` at compile time.
- `overlay_loader.c:3857` returns0 immediately when inactive, before candidate
  lookup. The clean generated owned ranges are unaffected:
  `dirty_ram_interp.c:3016..3031` attempts verified compiled dispatch before
  its dynamic-loader branch at`3094..3095`.

These checks are implemented in the independent `runtime_bridge.cpp`; the
dedicated profile is a parent-owned staging step. No original profile, runtime
or guest source was changed by this audit.

Future source preparation should pin both shard122 occurrences and the exact
dispatch entry for`69D38`, the interpreter implementation, and the saved/BOOT
hook hash. At admission, bind the live copied bytes and frame to the active
transaction. The interpreted hook remains original guest behavior, not
SFC-owned arithmetic or host-created cleanup. Its existence is within the
already-allowed port scope; no additional approval is implied here.

## Why the commit-tail hook cannot mean completion

### Correction established after the first fail-closed connection

The initial guard incorrectly required the admission depth6 throughout commit
and treated `11F50` as the outer pop. Parent-run bounded fatal results narrowed
the rejection to `cleanup-arm-script`; HP/result/frame validation had already
passed. No input dump or extra runtime observer was used to diagnose it.

The pinned source establishes the missing nested call exactly:

- Opcode05 at `80011E87` has its signed-relative operand at `80011E88`.
  That operand targets `80011EE9` and its saved return is `80011E8A`.
- Original handlers `80069DE0/80069DF0` write operand+2 into stack[depth] at
  `80069E08`, increment depth at `80069E10`, and install the relative target at
  `80069E34`. Their complete source bodies and dispatch owners are now pinned.
- The existing six admission words remain unchanged. Commit/cleanup runs at
  depth7 with the seventh word fixed to `80011E8A`. This is a source-derived
  extension of the admission prefix, not a fresh arbitrary stack capture.
- The inner08 at `80011F50` pops to depth6 and pointer `80011E8A`; decoding
  opcode89 at that address yields operand `80011E8B`. This alone cannot emit
  a completion witness.
- The original caller continues its89/0D and nested calls. Its later08 at
  `80011E94` pops to depth5 and the original return `800173B1`. Only the next
  opcode82 decode at operand `800173B2` completes the existing outer boundary.

The corrected guard observes both original pops and both return decodes using
the existing semantic sites. Old depth6-at-arm, one-pop completion, changed
prefix, wrong seventh word and premature outer pop are rejected. The earlier
shared-depth/one-pop claim is superseded by this two-return contract.

Parent-run follow-up evidence: run004 completed the first owned exchange and
reached the next ordinary counter prompt without rejection. Run005 completed
an owned ordinary-hit/critical-counter exchange, admitted one subsequent PS1
reference encounter, and returned to the map without rejection (parent reports
exit0 for both). The reference admission proves the preceding owner epoch had
returned to idle through the corrected outer boundary. This does not yet prove
the second fixed-pair route or an actual enemy-death cleanup.

The original commit returns at`95DA4` to`93528`; the subdispatcher restores its
outer RA/SP and returns at`93530` to`69AF4`. V0=`6001` selects VM class6 through
table entry`800104A8`→`80069C48`, advances operand+1 to opcode`80011EF0`, and
traverses the title hook above. Neither`93530` nor`69AF4` is the normal script's
return.

Post-commit script operations`85/0B` at`80011EF0` and`80011EFE` invoke`80089860`.
The handler resolves the selected map slot and robot current HP, returning
`5001` if alive and`5003` if zero. The zero branch calls common death script
`800121F4` from`80011EF6` or`80011F04`. The common script itself calls nested
root`80010B6C` at`8001222F` and returns via opcode08 at`80012237`.

Later`90/07` at`80011F46` invokes`8008C2D8`. The scan covers74 map slots and
removes only occupied units with mapword+4 bit`10000000` and nonzero faction
mask`60000000`: map slot byte0 becomesFF, robot ID halfword becomes0, and linked
pilot ID halfwords become0. This is not a universal allied-death contract.
Never require original enemy identities to remain nonzero after this cleanup;
use captured addresses and a typed removal disposition.

The inner cleanup script ends with`90/07`, `89/0B`, `82/01/01`, `51/00/00`, and
opcode08 at`80011F50`. Its handler`80069F18` pops the VM stack, updates depth at
`8013BF98` and pointer at`8013BF78`, and returns`F000`.

## Minimum causal witness for a future adapter

Use bounded host state tied to the exact admission token, not a guest logger.
Capture the reviewed VM depth/stack prefix/return-top and original outer frame
at admission. Preserve those facts across both generated and interpreted CPS
returns. The eventual completion observation must bind:

- this transaction's result records and original commit endpoint;
- its original subdispatcher return and class6 continuation;
- the hash-limited title hook's return;
- the outcome-specific original death/remove path when required;
- the specific inner opcode08 at`80011F50`, followed by return decode`80011E8B`;
- the later caller opcode08 at`80011E94`, not any intervening nested opcode08;
- expected depth7→6→5 pops and exact saved prefix/top at each boundary;
- resumed outer opcode`800173B1` / operand`800173B2` with expected outer frame.

This identifies the calling script's next decoded opcode, not completed
execution of that opcode, an interactive map prompt, or finished presentation.
The pure model's `CleanupWitness` remains a value interface. The independent
`cleanup_guard` now implements its causal producer: admission contracts/RNG/
binding/token are retained, the exact original scan/two-pop boundaries are checked,
and only the final outer decode produces the witness. It does not equate a
matching final RAM snapshot with proof that those original operations ran.

## Outcome-specific remaining scope

First-kill kills the allied GM, whose event/disposition is not established by
the enemy-removal scan. Exclude it from an initial enemy-only runtime test even
though the value contract supports both directions. A reverse/counter kill
kills the enemy Dra-C and is the implemented smaller target. At the original
removal-scan entry require exactly one eligible actor, the captured enemy with
death flag`10000000`, nonzero faction mask and a single soldier pilot endingFF.
After that exact scan returns, require its captured slotFF/robotID0/pilotID0,
then the specific inner and outer pops/decodes. A nonlethal owned/reference path
requires the same scan occurrence with an empty removal set.

The flag writers are in89/06 handler`800961A0` (stores`800963B0`, `80096C48`),
not the constants inside95DAC's morale scans. The approved saved RAM contains
plausible loaded89/06 script entries at`801C0688` through`801C06F6`. Future
residency/reachability is not inferred from those bytes. If a nested event does
not reach the reviewed scan, the transaction remains pending; unknown, stale,
reordered or contradictory completion events reject. The owner never sets a
success bit merely because nested behavior has not yet been proved.
