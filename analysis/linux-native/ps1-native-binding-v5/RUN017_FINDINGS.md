# Run017 shared predicate callback routing

## Observed failure and exact implementation mismatch

The saved run017 audit reached input_accept=1, confirmed=1, calculation=1 and
branch_accept=1, then reported first token_failure=branch_decision with
sequence_reject=1. Source rejection stayed at nine. No guest value or first
failure address was added to the audit.

The generated hook in shard148 invokes srw_native_skip_branch at800B9EFC for
every original D0/02 predicate. The FF0C scenario contains ordinary D0/02 calls
at opcode801928FF / operand80192900 / flag014C, and opcode80192910 /
operand80192911 / flag0112. Those queries are not the single skip test at11E52.

v4 Binding::branch called Machine::choose_true_arm for any hook while started
and not committed. Machine correctly rejects choosing a branch outside its
owned testing phase. Thus the binding incorrectly converted a normal later
shared predicate callback into cancellation. The coarse audit does not prove
which ordinary predicate was the first callback; the unconditional dispatch
mismatch itself is directly demonstrated by the source.

## Minimal v5 correction

Only Binding::branch runtime logic changes. Source/timeline validation still
runs first. The pure decision method is called only during Phase::testing;
all its existing frame, flag, source, result16, occurrence and one-shot checks
remain unchanged. During other ordinary phases the callback returns0, so the
generated code leaves its original predicate variable unchanged.

A repeated callback for the same owned occurrence while Phase::selected is
still rejected with branch_decision. It cannot be mistaken for a new ordinary
query or request another skip choice. No pure API, generated hook, source pin,
RAM write or persistent setting is changed.

## Audit of all existing hook classes

- D0 predicate: universal original D0/02 site, now phase-routed as above.
  Only the owned test changes the local predicate. Normal other queries pass.
- CONFIRM_ENTER and enemy/player confirm callbacks: Adapter already ignores
  non-prompt/wrong-profile calls and returns false. When it owns a prompt it
  checks occurrence, current script, prefix, native frame and fresh packet.
  Owned mismatches still invalidate. No additional routing change is needed.
- COMMIT_ENTER/TAIL: ignored before an owned battle or after its authenticated
  commit has completed. During an owned battle, unexpected/duplicate/wrong-phase
  commit hooks still reject. The branch machine forbids an ordinary89/05 except
  the exact original commit after the fixed shared scope. BOOT contains only
  the expected subtable pointer reference80122774 to957A8 and no direct J/JAL
  to that entry. There is no demonstrated unrelated benign commit to silence.
- VM dispatch/return: these are universal pairing/ownership observations.
  Every original pair must retain occurrence, native return frame and stack
  transition checks. Silently dropping an unexpected pair would break proof.
- VM root reset: always invalidates existing ownership. It is a lifecycle
  barrier, not an unrelated callback to pass through with the old token.
- Input decoder notifications: each completed port/packet must preserve the
  sequence and native decoder frame. Invalid packets or sequence failures
  disarm. Normal P1 begin only invalidates the previous packet, retaining the
  already established release arm under the existing begin_packet contract.
- Unknown event, reentrancy, invalid timeline/source/native identity: remain
  fail closed. Non-target predicate routing does not bypass these checks.

The commit, input, VM, packet and lifecycle logic therefore stays byte-identical
to v4. Only the shared D0 action dispatcher needed a new normal-pass distinction.

## Regression coverage and limits

The standard positive shared route now executes both source-evidenced ordinary D0/02
queries, with original masked predicate values0 and40. Both callbacks return0
without changing CPU/RAM, counters or owner state. Original commit and outer
exit must still complete. Tests retain owned testing mismatch/duplicate
rejection and cover unowned confirm/commit callbacks, unexpected active commit
rejection, and inert already-completed commit callbacks.

All source and outcome restrictions from v4 remain. Enemy slot07 still needs
its separately justified opaque outer-prefix implementation. Host tests are
not game-result comparison. No game execution, new guest logging or GitHub
write was performed for this package.
