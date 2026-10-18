# Post-restoration fixed return counts, v1

Diagnostic-only companion to the successful original-voice semantic skip binary. It classifies one existing, source-qualified VM operation's return sequence using fields the title decoder already captured. It changes no tape, guest instruction, callback, device operation, timing rule, or functional guard.

## Contract

Only an active accepted scope and the existing validated original post-restoration VM site, wrapper target, opcode/subcommand, depth and saved caller prefix qualify. No added RAM/GPR access is performed. The three mutually exclusive per-return categories are:

- `immediate`: completion without a previously observed qualifying pending return.
- `pending`: an observed qualifying pending return.
- `completion`: completion following one or more observed qualifying pending returns.

Their combined increment count is capped at 1,000,000 per accepted scope. Unknown returns, duplicate completion or cap overflow invalidate the summary; they do not change functional flow. A successful normal tail emits one summary, cancellation emits one incomplete summary, and a new timeline discards old counters. An unobserved operation is incomplete. Output fields are these three counts and `valid`, `incomplete`, `capped`. There are no guest values, addresses, register/argument values, PC values or per-call timestamps in the output.

Exact `PSX_SRW_POSTRESTORE_COUNTS=1` opts in. Other values leave counting/reporting disabled. Environment lookup and terminal output preserve errno. No previous tracing/profiling mode is enabled by this addition.

`immediate` does not prove an internal branch or flag value. The inherited native guard authenticates its original hook spans, not this command's entire second-level implementation or copied carrier at the live callsite. The companion classifies the existing decoder's observed sequence. It cannot authenticate live palette invariance or authorize fade retiming. The separate frozen source design remains runtime-ready=false.

## Source and build

`prepare.py` accepts only the pinned existing decoder/header/semantic bridge and produces a fresh private source directory. Removing its marked additions reproduces each original file byte for byte. Existing guest-access expression sequence is checked. The only new class state is the bounded host counter. Both class consumers, title decoder and bridge, are rebuilt with the new header first; no other object contains this private Decoder or Host definition.

`build_o2.py` uses the frozen voice baseline (binary SHA 098341973ed5a702039f0f35f56fe017516cb7fbdc4a388c8cbe837984258aa2), rebuilds those two TUs at O2 and reuses 467 objects. All 469 objects are linked into a separately named private binary. Input/source/object hashes are verified before and after build. Header/compiler system dependencies are inherited; this is not a hermetic build.

```
python public/visual-skip-postrestore-counts-v1/prepare.py --output private/visual-skip-postrestore-counts-prepared-v1
python public/visual-skip-postrestore-counts-v1/test_prepare.py
python public/visual-skip-postrestore-counts-v1/test_bridge.py
python public/visual-skip-postrestore-counts-v1/build_o2.py --prepared private/visual-skip-postrestore-counts-prepared-v1 --output private/visual-skip-postrestore-counts-native-o2-v1
python public/visual-skip-postrestore-counts-v1/run_trial.py --binary private/visual-skip-postrestore-counts-native-o2-v1/SRW3_UI_Native_Prototype --run private/visual-postrestore-counts-square001 --port 4558 --square
```

All output paths must be absent; reuse a fresh authorized private path for another trial. The trial copies the original slot7 state, uses the same ordinary one-frame Square fixture and existing bounded control-command allowlist, and quits normally. It retains original voice settings and the previously qualified copied profile with overlay_cache=false. No fade optimization is included.

## Validation

Pure counter tests, actual decoder integration and original/current policy differential fixtures pass at O0/O2/NDEBUG/UBSan/ASan. The existing strict-result negative fixture is updated exactly as in the approved 0/2/6 admission revision, replacing a valid miss with a rejected lethal flag. Original and added decoder versions both pass the same 1,834 policy checks. Bridge tests verify exact opt-in values, three fixed fields, cancellation validity and errno preservation. Synthetic tests do not execute a game.

An independent read-only review verified all prepared manifest hashes and the exact inverse, and found no functional policy change or new guest access. See `native-validation.json` for the fixed native trial outcome. Counts are invocation counts, not CPU-time proportions. Diagnostic timing is not an optimization benchmark. No product change or speed improvement is claimed.
