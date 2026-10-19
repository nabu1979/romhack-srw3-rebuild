# Ordinary manual-counter receipt v3: finite Start-return correction

This private authored revision retains v2's corrected scenario-1 route and
corrects an overly narrow action-kind check after the real Start decision.
At 12779, kinds 0/1/3/4/5/6/7 all reach the original 12790 return; kind 2 and
values above 7 remain unsupported. The sampled existing View.menu binds each
exact raw return (5001 OR kind shifted left once), with unchanged operand.
The original full-byte/whole-RAM proof is sfc-ordinary-saber-start-source-v3.

The first version's scenario-index mistake is preserved in its history. The low nibble checked at `80150391` is not progress byte `+0x12`,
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
and two legitimate waiting cases plus six equivalent kind variants (48 cases), including the main dispatcher continuation.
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

`sh public/sfc-ordinary-saber-producer-receipt-v3/run_tests.sh` passes 62,751
synthetic checks in O0, O2/NDEBUG and ASan/UBSan. Three original-source tests
pass in normal and optimized Python; 68 source identity/assertion checks pass.
Negative cases include scenario 9, changed body/root, alternate dialogue flags
and returns, changed records, wrong callback, event continuation replay,
malformed stack pop and old card lineage. No saved game or native process is
used by these tests.

Source contracts: `sfc-ordinary-scene-index-source` and
`sfc-scenario1-event11-source`. The older scene-9 proof remains conditionally
valid for scene 9 and is not widened or silently substituted.

No new license grant. Existing dependency notices retain their original scope.

## Bounded failure classification

Eight fixed reasons identify existing discard branches: lifecycle/snapshot,
weapon selection, changed response, unexpected path, Start choice, action kind,
event condition and menu cancellation. The native wrapper may print only the
first discard reason per process. No guest value, script address, RNG state,
new read, new admission or success log is introduced. Error preserves the
Notice including its reason. Exact revision normalization proves all previous
inspection order and guards remain except the finite kind correction. Tests
cover all 256 input kinds, exact raw/operand failures and all eight reasons.

The run004 cause remains unconfirmed; this source correction alone does not
claim to explain that run. No native v3 game result is included here.
