# Ordinary action candidate v6: fixed record-failure components

Private prototype, no new license grant. `native_ready=false`; no battle API.
This revision refines the v5 `move-record` failure into ten fixed host component
names: origin writer, destination writer, eligibility, planner, next step,
interpolation tick, cancel, cursor refresh, viewport operation, and other control.
They identify existing source-qualified Lease call sites. No live PC, field,
register, actor, RAM or RNG value is logged, and no success log is added.

`diagnostic_recipe.py` checks exact forward and reverse transformations to frozen
v5. Only the existing error mapper/call and enum list differ. Guard expressions,
guest reads, success paths, state updates and guest effects remain identical.
Nine synthetic corruption cases assert the distinct record-rejection components
and complete host output/state preservation. Original v5 and run005 stay frozen.

The original 199 stationary nodes and 85 movement nodes / 135 cases are unchanged.
Unknown paths still revoke or reject. Original PS1 movement and costs remain;
this is not final SFC movement. A rejection identifies a host expectation that
failed, without establishing a game bug. Post-handler guest changes cannot be
called failure-atomic or rolled back by the read-only candidate.

Run `sh run_tests.sh`. Source and frozen-predecessor checks precede host tests;
test binaries use /tmp. No game/save or real seed input is used. Native phase
identification is pending at this freeze. No normal battle is authorized.
