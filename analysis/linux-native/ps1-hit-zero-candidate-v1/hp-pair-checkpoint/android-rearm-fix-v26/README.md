# Android rearm fix v26 (local candidate)

A verified outer-exit receipt used to be destroyed by an unrelated later source rejection while its one-shot lock survived. This could leave Square closed until a root/epoch reset.

The new Adapter suspension retains only historical terminal completion, never a failing current frame. Binding selects it only for `source_reject`, outside tracked/exit-watch ownership, already awaiting a next prompt; invalid epoch is excluded. All general cancellation, sequence/duplicate-return, reentry and timeline-reset behavior stays destructive. The next known prompt still independently authenticates current source, frame, menu, timeline and later occurrence, then requires a new release and Square. Uncommitted and commit-only tokens cannot use this path. No game/result/HP writes or guest semantics change.

## Focused evidence

`test_terminal_rearm.cpp` reuses the existing input-v2 fixture helpers. O2 with warnings-as-errors: 379 checks passed for both player/enemy prompts. The same test against the old Adapter fails its first terminal-preservation assertion (exit 1). Tests cover fresh rearm, old token rejection, uncommitted/commit-only refusal, duplicate outer-return revocation, general cancellation, root change, stale occurrence, and terminal→ordinary Circle→Square. New Binding TU compiles with the unified candidate headers and existing dependencies.

The device report is not yet attributed to this path. Sticky-invalid source caching is separate. These are focused host checks, not Android runtime validation. Parent-owned `native_bridge.cpp` diagnostics are a separate addition; all TUs must use these same headers during any later build.
