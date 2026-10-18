# Private source preparation

`prepare_owned_source.py` validates the exact UI BOOT, shard136, shard137 and dispatch SHA256 identities from the owned-result plan. It validates the four resolution sites plus the two additive commit-lifecycle sites, CPS continuation ownership, and the identical main/overlapping-alias result-store and epilogue tails. The complete original commit function and its entry/final-tail hashes are pinned separately. It will not accept another generated identity or an already patched input.

## Verification only

From the project root:

```sh
python3 public/sfc-owned-trial/prepare_owned_source.py \
  --verify-only \
  --boot private/project/disc/SLPS_025.30 \
  --shard136 private/project/generated/SLPS_025.30_full_136.c \
  --shard137 private/project/generated/SLPS_025.30_full_137.c \
  --dispatch private/project/generated/SLPS_025.30_dispatch.c
```

This verifies additions in memory and prints a source-free report. It does not write a generated shard, build, install, or run the game. `source-verification.json` records the completed pinned-input verification. The original 217 / 273 instruction-store lines and all original source bytes are retained by the additive patch.

The commit-specific checks retain all 28 original store lines and seven intermediate CPS transfers, verify all 49 commit entry/continuation dispatch sites, and identify the single normal return tail. No intermediate helper return closes the commit lifetime.

## Explicit preparation

Replace `--verify-only` with `--components-root public --output-dir private/owned-trial-source`. The private parent must exist; the output directory must not exist. The output must resolve below the `private` sibling of the components root, outside all input directories. Public paths, existing output, symlink escapes, and unsupported CMake path characters are rejected. Directory/file modes are restricted to 0700 / 0600.

Preparation writes the two private shard copies, `owned-trial.cmake`, and a manifest. The fragment adds only the listed self-authored components to `psx-runtime`; choosing the prepared shard copies for a private build remains a separate step. Originals and dispatch are never overwritten. Input and output hashes are rechecked before preparation reports success. A write error may leave an incomplete private output directory, which must not be used.

## Integration contract

- The four resolution hooks and `commit_enter` use the C ABI `int srw_sfc_owned_NAME(CPUState*)`; `commit_finish` uses `int srw_sfc_owned_commit_finish(CPUState*, unsigned latched_return)`. Declarations follow the generated header include. The bridge returns 0 when inactive and 1 when accepted; failure does not return.
- Admission is after the 9426C slice check and before its first guest instruction.
- Evasion/barrier additions run after the original JAL link, delay slot and deferred-cycle flush. Accepted paths check interrupts at 94624 / 94D40, then return through CPS. Inactive paths retain the exact original helper transfer. No skipped-helper cycles or host-branch guest instructions are fabricated.
- Publication is after the 95194 slice check and before its first guest instruction. Accepted publication flushes deferred cycles, checks interrupts at 95758 and jumps to the same C function's original tail. It never dispatches into the overlapping alias. The main and alias tails are unchanged.
- Commit entry is after the 957A8 slice check with cost 28 and before the first guest instruction changes SP. CPS continuation entries bypass this hook naturally.
- Commit finish is only at the unique 95DA4 normal-return tail. It follows every original map store, saved-register/SP restoration, target latch, delay slot and deferred-cycle flush, and immediately precedes the original interrupt check. It receives the actual `_jt_80095DA4` local. Both commit-hook results are explicitly discarded: neither can skip an original instruction or replace the original PC assignment/return. See [commit-lifecycle-design.md](commit-lifecycle-design.md).
- Lifecycle stages 7 → 8 → 9 belong to the owner/bridge. Stage 9 is terminal for this trial and save/rewind exclusion remains active. Reaching this tail is not a claim that the outer script or every game writer has completed.
- Overlay DLL, COSIM and PGXP builds are compile-time errors. Runtime slice/backend/profile/save-state gates remain the bridge's responsibility. This preparation does not prove game behavior or full cycle equivalence.

## Pure tests

```sh
PYTHONDONTWRITEBYTECODE=1 python3 public/sfc-owned-trial/test_prepare_owned_source.py
```

The 38 tests use self-authored synthetic C and temporary fixtures only. They check placement, inactive/active CPS order, exact source/store retention, unchanged aliases, callback ABI, no invented guest cycle steps, rejection of unsupported compilation modes, input mismatch and private-output restrictions. Synthetic C executables exercise the inserted host branches. No real generated C is compiled by the tests and no ROM/RAM/state is included in their fixtures.

The commit fixture is compiled at O0 and O2. Entry and final-tail slice yields do not complete the transaction; repeated intermediate CPS returns remain unfinished. Resuming the final tail forwards restored registers/SP and the latched return target to the finish hook before interrupt polling. Inactive hooks preserve the same original stores and CPS flow. Mock duplicate-entry, duplicate-finish and finish-before-enter failures reach the corresponding guard and cannot continue through its nonreturning failure. These tests prove splice forwarding and order, not the production owner's complete admission checks or exactly-once behavior of all game writers; the latter are separate tests and claims.

## Real bridge with synthetic runtime

```sh
PYTHONDONTWRITEBYTECODE=1 python3 public/sfc-owned-trial/test_runtime_bridge_mock.py \
  --report public/sfc-owned-trial/runtime-bridge-mock-tests.json
```

The runner compiles the actual bridge and pure components against the current runtime `cpu_state.h`, with self-authored runtime stubs. The current six-hook report contains29 cases establishing:

- Unsupported overlay/COSIM/PGXP compilation is rejected by the real bridge.
- Unset or empty opt-in returns 0 from all six hooks, preserving the entire CPU byte representation and 2 MiB synthetic RAM. Null CPU is also tolerated while inactive.
- Each hook stops with exit 86 on an invalid profile, absent explicit input, nonexistent file, or a one-byte synthetic file. Any runtime callback would instead terminate with 91, so these rejection paths also prove that no runtime read/write/save-state callback was reached.

No private game input or generated shard is used. Active admission/publication, callback reentry, and actual save/load/rewind exclusion remain outside this mock's coverage. The source-hashed report is a native test result, not game-play evidence or an ARM runtime result.

The six-hook early-rejection/disabled-state mock is distinct from the six-site CPS preparation tests above. Active lifetime, guest endpoints and original native execution remain separate validation stages.
