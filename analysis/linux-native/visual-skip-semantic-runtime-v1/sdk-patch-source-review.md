# Source proof of the three OpenBIOS SDK transformations

2026-10-18. Static source, ROM and previously approved saved-state inspection
only. No guest execution, recapture, new guest logging, or original-file edits.
The verifier and this report contain no original game-byte payload.

## Result

The complete SDK interval `[800F0000,8010C304)` in the approved saved fixture
equals the pinned original BOOT after exactly three source-derived 16-byte
transformations. There are 11 changed words, with no other difference in the
115,460-byte interval. Entire enclosing routines of 112, 112 and 104 bytes also
match the independently constructed forms.

`verify_sdk_patch.py --root <workspace-root>` reproduces the static comparison.
Its `verify(root)` interface returns three `(address, expected_bytes)` pairs for
private-header generation. Public command output is hashes, counts and booleans.
`PINS` exposes all eight protected source-input hashes. Every source is checked
before and after verification. Saved-state bytes are comparison inputs only;
none constructs an expected instruction.

## Producer and recognition

- The pinned OpenBIOS profile copies kernel data from ROM `BFC1E4D4` to RAM
  `500`. Its B0 table is at `49CC`; entry `57` points to `BFC05BB0`, labeled
  `getB0table` by the existing ELF-derived seeds.
- `OpenBIOS_full.c:93469–93503` passes the original caller return address to
  `patch_hook`, with the B0-kind argument zero. The three original SDK sites
  independently establish selector `57`, vector `B0`, and their return address.
- `patch_hook`, starting at generated line 129027 (`BFC07E84`), selects its
  B0 recognizer table at `BFC0A480` and mask at `BFC0A4FC`. It hashes 16 words
  starting at the caller return site. The arithmetic translation in the
  verifier follows `patch_hash`, generated lines 128193–129025
  (`BFC07DBC..BFC07E80`), including the per-word two-bit mask selector.
- Hashing the original BOOT, rather than the saved bytes, selects the following
  existing ROM table entries:
  - Return `8010A61C`: hash `C29DF18F`, `patch_card2_2_execute`, `BFC080D0`
  - Return `8010BE28`: hash `F803A6A6`, `patch_pad_1_execute`, `BFC0810C`
  - Return `8010BEA0`: hash `CEF165BA`, `remove_ChgclrPAD_1_execute`, `BFC08220`

The hash is proof of which compatibility handler this pinned BIOS selects for
the pinned original source. It is not used as a live-RAM acceptance checksum.

## Exact transformation

For each return site R, the selected handler constructs an unconditional branch
and stores it at `R+8`; it writes a NOP at `R+12` and returns success value one.
The common `patch_hook` success path then writes NOPs at `R` and `R+4`, and
requests the ordinary cache flush through A0/44. Success value two follows a
different path and is not the case here.

- `patch_card2_2_execute`: generated lines 131321–131445; branch displacement
  9, reaching `8010A64C`. `R+4` was already NOP, so three words change.
- `patch_pad_1_execute`: lines 131581–131939; branch displacement 11, reaching
  `8010BE60`. Four words change.
- `remove_ChgclrPAD_1_execute`: lines 132491–132682; branch displacement 7,
  reaching `8010BEC8`. Four words change.
- Common zero stores are at BIOS PCs `BFC07FDC` and `BFC07FE0`, generated lines
  130401–130415. The verifier decodes each handler's existing branch-construction
  instructions from the ROM and checks their equality with the generated source.

All other bytes are copied unchanged from the original BOOT when constructing
the expected SDK image. No arbitrary ignored difference, address-only exception,
snapshot-derived instruction or whole-function exemption is involved.

## Meaning and limits

These are pre-existing OpenBIOS compatibility rewrites of SDK kernel patchers.
They avoid the SDK writing patches for a different BIOS implementation while
applying OpenBIOS-specific behavior. The named handlers also have non-text
effects: card2 sets the kernel word at `4C04` to 40; pad sets the slot-change
flag at `AEF0` and binds the SDK start/stop slots to the BIOS helpers; remove
ChgclrPAD sets the kernel flag at `AEF4`. Source recognition does not establish
the current values of those separate data fields or arbitrary call equivalence.

Generated direct callers are `A3F0 -> A5FC`, `BA9C/BB2C -> BE80`, and
`BAD0/BB2C -> BE08`. This review does not claim that a direct-call search proves
global unreachability. Authenticating their text is not a request to execute
them, does not insert a semantic-skip call to them, and does not certify their
original generated native bodies for modified RAM.

The safe admission use is exact live comparison of the three transformed
16-byte slices plus the existing original-image/native guard on all four
complement intervals. Preserve forced-interpreter-span and overlay-owner
refusals. Leave these changed instructions to the ordinary dirty-RAM
interpreter route; do not bless or overlay them as native code. Every SDK byte
then remains authenticated, while existing execution and semantic-ownership
obligations retain their independent force.

## Reproducible aggregate evidence

- Original SDK SHA-256:
  `d99b784778ba46fbe79d3ed274cd947ad86aa71d019220fd515bd25e82d1fd5d`
- Transformed SDK SHA-256:
  `8ac0e3cf507c850d6a9d8901d42aaeb1bb4efd0dc5b64589e8a667c0b445b2d2`
- The verifier reports all three original/transformed whole-routine hashes and
  transformed-slice hashes. Its main command passed with `verified: true`,
  `entire_sdk_matches_source_transform: true`, `changed_words: 11`.

## Read-only integration addendum

Reviewed the resulting adapter, preparer, pure identity test, prepared-v4 header
and v5 one-TU build evidence. No integration mismatch found in this narrow check.
The broad original three-range forced-interpreter-span refusal remains before
the split SDK checks. The game/scene guards remain unchanged. Four original-SDK
intervals plus three exact 16-byte comparisons cover the whole SDK exactly once;
there is no gap. `native()` neither blesses reference bytes nor installs an
overlay or changes guest code. The existing range-check API compares identity;
its separate blessing API is not called by this path.

Independently compared all three generated private arrays with fresh verifier
output. The prepared metadata header is append-only relative to prepared-v3,
and its sole prepared-source consumer is `runtime/semantic_runtime.cpp`.
The actual build map replaces that TU only and reuses 467 other objects.
The only prepared-file changes are the adapter and its metadata header.
The existing pure test source and result record exact coverage, null rejection,
and rejection/restoration for each of the 48 slice-byte mutations in O2, UBSan,
and ASan builds. This review did not execute a guest or repeat the running trial.

- Verifier SHA-256, unchanged:
  `695f821eedf04a11c4bdc004d258bcca945eebdf014cace0e11c8912f6ad1cfb`
- Reviewed adapter SHA-256:
  `a93d58b6d269241c72cff12b9feab2e21f2c03f9b2f197ec6057c945f459e8bd`
- Reviewed preparer SHA-256:
  `5b134bb9cd816c44b40bec8432705a9dc6582c99b42a5f4a1a96a44908b5a874`
- Reviewed private metadata-header SHA-256:
  `1684962b1a7657c14d55e4f017fabae0b6f8a2753c9eb398de6da95d921157db`
