# Ordinary scenario index: source-derived correction

The first ordinary-saber receipt incorrectly equated the retained low-nibble
predicate at `80150391` with the archive scenario index. They are separate
storage locations. A conditionally correct scene-9 event proof does not make
scene 9 the current scene of the ordinary first-scenario card route. The old
receipt, owner, runtime and rejected native run remain preserved.

The original game supplies the archive selector from byte `+0x12` of the
progress object rooted at `8013BD3C`. The finite source chain is:

- `8006C5F0..8006C64C`: apply copies exactly `0x10C` bytes from SYS payload
  offset `0x208` into the progress object. The scenario byte therefore comes
  from SYS offset `0x21A`.
- `8006CCD8..8006CD2C`: ordinary serialization copies exactly the same
  `0x10C`-byte progress block to payload offset `0x208`.
- `800BA2B0..800BA2CC`: the original BF/01 caller loads progress `+0x12` into
  `a0` and calls `800B2198`. The separate byte at `80150391` is not read here.

The tests evaluate these actual authenticated MIPS instructions over invented
RAM for four selectors, including distinct values 1 and 9. They compare the
complete copied block, every store address/width, the selected argument and
return address. The unrelated low-nibble guard is preserved. Its full gameplay
meaning is not established or generalized by these tests.

Run `python3 -B public/sfc-ordinary-scene-index-source/test_source.py` and repeat
with `-O`. Both modes pass three tests. No saved game, card, live memory, seed,
game process, observer or new logging is read or written by this test package.
This package does not authorize a battle. A replacement receipt must separately
pin the correct scene body, follow its actual event-11 control flow, retain the
real manual selection and exact caller/stack contract, and reject other scenes.

The earlier scene-9 proof remains valid only under its stated scene-9 condition;
it must not be silently widened or treated as the scene-1 proof.

Private authored prototype; no new license grant. Existing dependency notices
retain their original scope.
