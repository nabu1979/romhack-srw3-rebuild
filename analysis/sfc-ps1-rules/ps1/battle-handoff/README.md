# Independent one-battle verification

The reviewed capture supports one bounded ordinary action/counteraction: two regular enqueues, 42 display steps, and two later raw HP commits. It does not establish global exactly-once or exhaustive CPU/DMA/host write coverage.

- `REPORT_ja.md`: conclusions, timeline, missing-after classification, and limits.
- `verify_public_evidence.py`: validates the published numeric/hash evidence without private game files.
- `verify_private_capture.py`: independently checks the existing private RAM/snapshot boundaries, all observed CPU writer/after pairs, and the public projection. Does not run a game.
- `test_public_evidence.py`: 25 tests, including 20 negative controls and four CPU store-decoder tests; passes normally and with Python `-O`.
- `public-validation.json`, `private-audit-summary.json`, `validation-tests.json`: numeric verification outputs, with no raw game bytes or private machine paths.

Published layout, with `runtime-manifest.json` and `observations/` beside the scripts:

```sh
python -B verify_public_evidence.py .
python -B test_public_evidence.py -v
python -B -O test_public_evidence.py -v
```

An explicit evidence-directory argument is supported in every layout. In the local review layout, the test's default falls back to the sibling `evidence/` directory. Output defaults to stdout; an optional `--output` accepts a new file outside input directories and never replaces an existing file.

The private audit records 802 CPU notifications, 548 immediate after pairs, and 254 explicitly classified unpaired notifications. All 144 published semantic-field writes have after pairs. The oversized 256-candidate watch produces 600 notifications beyond the statically supported 116-row extent; those are not treated as raw-unit HP writes.
