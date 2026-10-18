# Fixed neutral native-v1 normal-control harness

New authored test harness, no new license grant. The game is not run by tests or
`--verify-only`. Original files are read-only; each actual trial uses a new private
copied-state/card directory. Both profiles are pinned to the built binary
`786b936dd2c80732a210d513894d8f027ce116fcc43a5699c4e76af64e04b259` and its neutral
build-validation schema (39 fresh compiles, 31 host TUs, 21 old host removals,
480 linked objects).

Read-only preflight or a new actual run (omit `--verify-only` to run):

```
python3 -B public/sfc-profile-neutral-harness/run_trial.py \
  --profile rifle_fixture_v3 \
  --binary private/sfc-profile-neutral-native-o2-v1/SRW3_UI_Native_Prototype \
  --run private/sfc-profile-neutral-rifle-run001 \
  --cards private/run009/saves --port 4487 --require-card-roundtrip --verify-only
```

For saber use `--profile gm_saber_initial_nonlethal_v1`, a distinct new run
`private/sfc-profile-neutral-saber-run001`, and another available port, e.g. 4488.
Omit `--require-card-roundtrip` when testing its first fixed battle only. No run
folder is made during preflight. The exact static-only configuration used by the
previous successful rifle/card and saber trials is retained in both modes.

## Copied inputs and the actual buffer receipt

Rifle retains its original slot10 state and ordinary ring; saber retains its
original slot7 state and previously verified saber ring. These inputs are neither
regenerated nor edited. The source card pair must be supplied explicitly and must
match the initial snapshot's BIOS directory cache. The previously valid run009
pair is the known trial seed; silently creating empty cards would reintroduce the
cached-TOC mismatch. Both source cards are copied as complete 128KiB files.

The source PST file SHA check is only an input-identity check. The ordinary load
request acknowledgement is not apply/commit success. Native `boot_state` passes
the actual accepted original `file,file_len` buffer to the new wrapper before
free; this is the compressed PST file, not decompressed RAM. Its native receipt
requires apply plus final loader commit, and rifle additionally requires its
current checkpoint/Circle. The harness does not read or log that buffer. It
records `accepted_buffer_hash_observed_by_harness=false`; guarded native admission
is separate evidence that the mandatory receipt check succeeded. No filename
hash or control acknowledgement alone is called an accepted-buffer observation.

## Normal controls and TTY stages

There is exactly one programmatic savestate load before admission. Reload,
reboot, memory/register reads, guest instrumentation and alternate trial owners
are unavailable through the harness. All old `SRW_SFC_*` and visual-trial
settings are cleared; only the new neutral options are supplied.

Rifle sends the already-verified one-frame Circle input, waits for one complete
battle and then opens ordinary-card TTY controls. Saber opens TTY after initial
restore: use the normal weapon menu, select beam saber, return to the counter
prompt, and confirm the battle. Exact numeric button order was not retained in
the old saber runner; this harness does not invent an automatic replay. Every
actual input is retained in the new private result, with its phase. Each press
waits 0.5 seconds for normal release progression; use intermediate screenshots to
confirm the selection. Once admission is seen, further presses are blocked until
`await_cleanup` confirms completion.

TTY accepts one JSON object per line:

```
{"cmd":"press","buttons":57343,"frames":1}
{"cmd":"wait","seconds":1}
{"cmd":"shot","name":"saber_selected.png"}
{"cmd":"await_cleanup"}
{"cmd":"finish"}
```

Only use the example Circle when it matches the currently displayed normal UI.
Other button masks are ordinary existing controller inputs, supplied by the
parent operator. Presses are bounded to 1–10 frames. Screenshots use new basename
`.png` files only; `initial.png` and `cleanup.png` are reserved automatic outputs.
After `await_cleanup`, TTY remains open for normal card UI. For rifle the known
route is map Save → “continue playing?” No → title CONTINUE → normal unit input.
New screenshots plus host card completion counts establish what actually happened.

The prior saber success ends at the next normal counter prompt. Map Save access
from that point is unproven; a second battle remains unsupported and must reject.
A saber first-battle result is not a card roundtrip result. The result separates
`battle_success` and `same_process_card_roundtrip_host_counts`. With
`--require-card-roundtrip`, overall `success` requires both Save and load completion
counts with the original internal ring-unchanged assertion. Without it, overall
success covers only the one selected battle/normal exit, regardless of card counts.

## Outcomes and preservation

Acceptance requires exactly one boot, admission, ring publication, causal cleanup
and Session completion, zero guard rejection, ordinary process exit0, and all
source binary/state/wire/config/source/card inputs unchanged. Runtime abort or
forced termination never counts as success. The copied initial state also must
remain unchanged; only copied ordinary cards may be changed by the original UI.
Private results retain request/control history, screenshot hashes and resulting
card hashes. No new guest/PC/RNG-value logger is used.

`test_harness.py` covers environment isolation, bounded action allowlists,
fixed-profile metadata and strict new lifecycle parsing. Preflight authenticates
the existing real binary/state/wire/card inputs without launching anything. The
parent performs all game runs and records images/UI interpretation separately.
