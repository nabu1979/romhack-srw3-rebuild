# Ordinary manual-counter receipt v2: scenario 1

This private authored revision corrects the first version's scenario-index
mistake. The low nibble checked at `80150391` is not progress byte `+0x12`,
which the original loader uses as the scenario archive index. The v1 scene-9
receipt cannot admit the intended ordinary first-scenario route. All v1 files
and its rejected native run remain preserved.

## Exact finite route

The Gate borrows one production Lifetime, with no bootstrap, battle, RNG-write,
save, restore or fallback API. It authenticates 26 BOOT spans and the exact
10880-byte scenario-1 body at `[8019141C,80193E9C)`, plus current progress index
1 and the scene root. It follows the real secondary-weapon writer, original
manual Start result, original event invocation, and return to `89/04`.

Event 11 starts at `80192844`. The three original EB/01 comparisons and F0
branches execute unchanged. The Gate checks each actual after-result:

- EB at `2844/284E/2858`: raw `6005`, unchanged operand, exact previous flags
  OR `100`, and unchanged saved event pointer.
- F0 at `284A/2854/285E`: raw `6002`, operand advanced by one, identical flags
  with `100` set. Dialogue branches have no receipt.
- E7/03 at `2862`: exact original pop/clear, saved continuation `80192863`,
  raw `F000`, and caller operand `80017012`.

The original instruction evaluator independently verifies all 40 route nodes
and two legitimate waiting cases, including the main dispatcher continuation.
Actual selected unit/robot/pilot records, roots, map cells, current coordinates
and EN stay bound to the receipt. There is no guessed whole-roster pilot match,
no host replacement of the original comparisons, and no generalized scenario
or dialogue authorization. Current roots use only the protected selected-row
extent, not the old invented 128-row envelope.

Other original guards are retained: the specific Dra-C/GM actor and weapon
mapping, adjacency, maximum EN, complete selected records, caller/stack and
source identity. Card operations invalidate old receipts through the same
Lifetime operation/progress lineage and do not change its RNG. Failure leaves
Gate state, caller output, guest bytes and ring unchanged. A successful receipt
is not a successful battle or general-play proof; `native_ready=false` remains.

## Verification

`sh public/sfc-ordinary-saber-producer-receipt-v2/run_tests.sh` passes 15,281
synthetic checks in O0, O2/NDEBUG and ASan/UBSan. Three original-source tests
pass in normal and optimized Python; 59 source identity/assertion checks pass.
Negative cases include scenario 9, changed body/root, alternate dialogue flags
and returns, changed records, wrong callback, event continuation replay,
malformed stack pop and old card lineage. No saved game or native process is
used by these tests.

Source contracts: `sfc-ordinary-scene-index-source` and
`sfc-scenario1-event11-source`. The older scene-9 proof remains conditionally
valid for scene 9 and is not widened or silently substituted.

No new license grant. Existing dependency notices retain their original scope.
