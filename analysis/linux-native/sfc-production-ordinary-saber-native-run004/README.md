# Ordinary saber native run004: receipt rejection

The scenario-1 v2 build cold-booted with a separate test root and a copy of the
known SYS card. Normal CONTINUE, phase end, GM movement/Wait and the enemy
counter menu reached the expected beam-saber choice. Selecting that weapon
produced selected=1. Choosing manual counter start produced start_pending=1.
The receipt was then discarded before producer_pending, and battle admission
failed closed with exit 86. No owned battle publication or completion occurred.

This is a genuine integration rejection, distinct from run002's premature
replay and run003's blank-input driver error. The previous source-index guard
was passed, but a normal owned battle is still not accepted. The original
inputs and source cards match their before-run identities. No restore or
new dynamic guest capture was used. This report includes fixed outcome labels
and a build checksum only, not game data, save bodies, seed records or images.

Next: compare the existing original-code entrance/continuation/exit contract
against the finite receipt path. Do not relax guards or claim a successful
battle from the weapon/menu progress. Private authored report; no new license grant.
