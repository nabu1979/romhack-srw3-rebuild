# Shared Session native test build preparation

Private prototype. New code grants no third-party license. Existing dependency
notices remain. No game payload or generated source is included.

This build recipe is being integrated with the new shared profile Session and
rifle adapter. The first native fixed-rifle trial has completed.

The frozen rifle-v3 native binary is the base. The initial recipe replaces its
main and rifle bridge objects, adds the Session and adapter objects, and reuses
all other objects. Five game shards and two restore copies stay unchanged.
Main gains exactly one explicit test-bootstrap call after the original rifle
reset and immediately before the existing CPU-cycle boot reset. Ordinary card
loads, pause/resume and restore callbacks do not invoke bootstrap.

The initial acceptance target is the same declared ordinary-hit ring, initialized
once at boot, followed by the existing exact rifle fixture admission, one RNG
publication and causal cleanup completion. It is not a production random seed
policy. Later card-load integration must retain the same running ring rather
than importing or reseeding it from a card. Snapshot and rewind restrictions
remain. The reviewed component manifest is ce762a013a45b0aebd37b2b69a52872310ab4ff283a4c1e2e46b50ee10a8bc5c and was verified before and after the build.

The three local recipe tests currently check exact original-main roundtrip,
refusal of changed main source, and compile-command argument handling.

## First native result

Four translation units compiled, 468 linked objects, 464 reused; all protected
inputs remained unchanged. Binary SHA-256:
68ec9eab89c5f5180ecbf93ed70ddddbf17fa70d1be5a76f416e605c731d5ad4.
One fixed host boot event, one publication and one completed-battle event were
reported. The original cleanup returned to the map; the process exited0 without
a guard rejection. The declared ring was initialized once by the explicit test
bootstrap. No card lease or product seed policy is connected by this build.
Ordinary progress saving tested in the earlier binary is not a claim that this
new shared Session already follows a card-load lifecycle.
