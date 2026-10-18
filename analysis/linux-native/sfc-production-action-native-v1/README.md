# Ordinary-menu pending probe, run001

Private authored test report; no new license grant.

The revision-1 native binary cold-booted from the production reservation root,
loaded a copied ordinary SYS card through CONTINUE and reached the map. Ordinary
selection produced two candidate-created events and one discarded event. The
second selection then stopped with the existing fixed failure category
`action-dispatch/result`, exit 86. Weapon-pending and confirmation-pending were
not reached. The first discard's precise cause is not identified by these counts.

Host counts were boot 1, generation 1, entropy requests 1, guest entry 1,
publication 0 and completed battle 0. One card load completed with the full-ring
unchanged assertion. There was no snapshot restore, battle, save or extra guest
logging. The source inputs and source cards passed unchanged checks. Run001 and
its private controls/screens remain preserved. Concurrent visual-worker execution
prevents interpreting timing as a performance comparison.

Static reinspection subsequently found raw-return/operand errors; corrected
source and synthetic negative cases are separately retained in
`../sfc-normal-attack-token-v2`. The runtime failure category alone does not prove
which guest instruction triggered the stop. This report records a failed pending
probe, not a successful normal-menu/battle implementation.
