# Route condition classification v2

Private diagnostic companion to frozen game v6 and game-admission-v1. It preserves
the exact existing animation predicate and short-circuit/read order, while adding
ten fixed rejection categories: call identity, live RA, wrapper SP, saved caller,
VM prefix/depth, animation return, root generation, input mapping, and the two
existing result-flag predicates. No value from any predicate is emitted. The old
strict flag tests remain unchanged; this revision does not broaden eligibility.

The existing 28 counters and animation-only report are retained, with ten more
fixed names. No extra guest reads or guest calls. All original game shards remain
byte-identical to v6. Header changes mean BOTH title and bridge objects must be
recompiled even though the bridge.cpp source text itself is unchanged.

Prepare a new private output from repository root:

```
python public/visual-skip-game-admission-v2/prepare_game_admission.py \
  --generated private/project/generated \
  --boot private/project/disc/SLPS_025.30 \
  --output private/visual-game-admission-v2 \
  --private-root private
```

Use the new output directory first in includes. Replace only
srw_visual_title_decoder.cpp and srw_visual_runtime_bridge.cpp objects in the
current host-admission/wait binary. Reuse shards, coordinator, runtime and wait
objects. Opt-in and harness behavior are identical to game-admission-v1: exact
PSX_SRW_VISUAL_SCOPE_AUDIT=1, and active-present detection selects the last
[srw-visual-scope] line specifically.

Validation: original v6 lifecycle/bridge tests, exact RAM/GPR expression sequence,
reconstructed predicate token equality, adverse condition labels, short-circuit
category tests, original-shard restoration, hash/output safeguards and fixed
output grammar, under five compiler variants. No native guest execution here.

Static motivation: the first admission-v1 native trial created a request and
reached animation, then failed only its route predicate. The existing C110/C108
checks refer to mutable battle-result bitfields, not immutable route identifiers.
This companion reports only which existing condition failed; any later expansion
requires a separately proven and reviewed result-flag contract.
