# Ordinary saber CLI v3: test-operation correction

This report separates two unsuccessful test operations from game/runtime
acceptance. It contains authored-code identities and fixed validation results,
with no seed record, card payload or screenshot.

- **Run002:** replay began while the logo was still displayed, before the title
  was ready. The operator stopped that new test. No final result JSON or battle
  acceptance was produced; this is not a v2 runtime correctness verdict.
- **Run003:** after ordinary CONTINUE, the replay reached the weapon list.
  A whitespace-only stdin line raised JSONDecodeError in the driver. The game
  then quit with exit 0 and no runtime-rejection event. Owned publication and
  completion counts remained zero. The source inputs and source cards matched
  their recorded identities. The test did not meet battle acceptance.

The isolated v3 driver ignores whitespace-only input before JSON parsing and
uses a v3 result schema. Exact reversal of those two edits reproduces v2.
Existing valid controls and their order are unchanged; malformed nonempty JSON,
unknown commands and out-of-range controls still reject. Runtime guards, game
code, original drivers and earlier runs are unchanged.

Five tests pass in normal and optimized Python. They execute the actual stdin
loop extracted from the authored driver AST with host stubs, without importing
its game-launching top level. Blank-only input has no control effects; inserting
blank lines around valid controls leaves all calls/results identical. Test
counts and driver identities match the existing private driver manifest.

For later native tests, replay starts only after the operator verifies the
required title/map state on the normal screen. This report does not contain or
anticipate the outcome of those later runs. Successful CLI parsing, a clean
quit or reaching the weapon list is not successful SFC battle acceptance.

Private authored validation; no new license grant. Existing dependency notices
retain their original scope.
