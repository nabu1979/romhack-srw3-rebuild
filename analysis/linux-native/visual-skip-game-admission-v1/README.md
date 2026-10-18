# Bounded title admission companion

Private local diagnostic addition to frozen game recipe v6. No prior source is
modified. The original 16 hook sites and all five generated shards are identical
to v6. Only the authored title decoder and runtime bridge C++ objects are replaced.
The title header changes only their internal C++ interface; no runtime or shard
C ABI changes. No license grant is added.

## Behavior

Existing decoder branch decisions increment a fixed 28-element host counter
array. A summary is emitted only when an existing ANIMATION_BEGIN notification
returns. The runtime bridge prints it only with exact
`PSX_SRW_VISUAL_SCOPE_AUDIT=1`. There are no extra guest memory reads, callbacks
into guest code, instruction hooks, input-value logs, RAM/PC dumps, state editing,
or relaxed admission conditions. All counts saturate; counters reset with the
existing decoder host-timeline reset. Each existing animation hook can emit one
summary, including when rejected before reaching host begin.

The fixed categories distinguish parser begin/owner/order and valid publication,
source-native rejection, VM ownership/reentry/return, root reset, prompt ownership,
confirmation entry/owner/generation and sample outcome, created requests, route
transition, animation stage/route/policy, and host begin refusal. Counters do not
encode guest values. `sample_wait` combines non-request outcomes other than
invalid/stale samples; it does not reveal held button values.

If no summary appears, this does not by itself prove an animation hook was absent:
an unusable host timeline can return before reporting. If a summary has
`request_created=0`, the feature did not create its request; parser and confirmation
categories narrow which existing decisions were reached. A created request followed
by animation stage/route failure identifies a later decoder boundary. This remains
failure classification rather than a guest observer.

The output line begins `[srw-visual-title]`, followed by the fixed category names
and decimal counts. It contains no variable text beyond those counts.

## Prepare and compile

From repository root:

```
python public/visual-skip-game-admission-v1/prepare_game_admission.py \
  --generated private/project/generated \
  --boot private/project/disc/SLPS_025.30 \
  --output private/visual-game-admission-v1 \
  --private-root private
```

The output must be a new private directory. Original BOOT, dispatch, shards, v6
recipe and authored dependencies are hash-checked before output is created.

Compile only the new `srw_visual_title_decoder.cpp` and
`srw_visual_runtime_bridge.cpp` with the new output directory first in includes.
Reuse every existing v6 generated shard object and the exact current runtime/wait
objects. Do not compile a second coordinator. The existing host-admission runtime
can be reused unchanged.

The summary runs after the animation-hook decision, so on acceptance it follows
host begin's audit line. A present acceptance harness must select the last
`[srw-visual-scope]` line, not the last line of every `srw-visual` category.

## Validation

`sh public/visual-skip-game-admission-v1/run_tests.sh`

- Full original v6 decoder and actual bridge tests retained.
- Additional tests classify success, absent request, stale-generation wait,
  invalid publication, confirm owner failure, route rejection, host refusal,
  native rejection, restore reset, and counter saturation.
- Original RAM-read and CPU-expression sequence comparison and unchanged-shard
  byte restoration checks.
- Exact opt-in and fixed output grammar tests.
- Five compiler variants: O0/O2/NDEBUG/UBSAN/ASAN+UBSAN.

The companion adds diagnostic host state and enabled stderr work; it is not a
clean performance baseline. Pure/fakehost tests do not execute the guest. Native
execution and acceptance are performed separately by the parent.
