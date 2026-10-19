# PS1 original no-animation route, private prototype

2026-10-19. Implementation resumed on the owner's explicit instruction.
This is a new route, not a claim that the previous output-masking prototype
already completed battle skipping. No new third-party license grant.

## Intended behavior

A fresh Square confirmation for one battle follows the original PS1 result
calculation. At the original animation-setting test only, a separately
authenticated local branch predicate selects the already-existing no-animation
arm. Persistent settings, pad banks, damage results, PC and VM operands are not
written by the host adapter. Original delay slots, interrupt checks, result
commit and shared continuation execute normally.

The attack confirmation (52/00) and enemy reaction confirmation (51/01) have
different input and return contracts. They are authenticated separately. The
new target does not start the old output suppression or VSync-wait shortening.
The existing UI-integrated input and ordinary Circle route remain the baseline.

## Source preparation

`prepare.py` requires fixed BOOT, dispatch, original generated-shard and retained
recipe identities. It inserts bounded notifications and three explicit game
adaptation calls: enemy local Circle, player local Circle, and the D0 branch
predicate. Removing marked insertions reproduces each original shard exactly.
It never stores game-derived C outside a fresh private output directory.

`python -m unittest -v test_prepare.py` currently passes five source-only tests.
This does not establish game behavior. Runtime modules are independently tested
and must be connected and exercised before this route can be called functional.

## Acceptance still required

- Square from enemy reaction and player attack confirmation
- Current battle result, HP, EN, ammunition and ordinary map return
- Same binary, same checkpoint, ordinary Circle comparison
- A subsequent battle confirming the request was not persistent
- Save/reopen consistency within the existing supported save mode
- Explicitly recorded hit/counter and miss/no-counter coverage; other result
  types are not implied by these cases

Actual physical controller/audio and handheld performance remain unverified.
Full future RNG-stream equality is not an added requirement; any observed
change in later RNG consumption is reported separately from current-result
consistency. SFC rule replacement remains paused while this minimum is built.

## First runtime trial, run014

The new Release binary was linked and run from the preserved player slot06.
One Square press was accepted and the original confirmation returned normally,
but the binding cancelled before the result-calculation receipt. The native
no-animation branch was not accepted. The ordinary animation route subsequently
returned to a visible map and a new test state was saved; process exit was zero.
This is an input-path success and a skip-path failure, not completed skipping.
See run014-validation.json. Root cause is still under investigation.
