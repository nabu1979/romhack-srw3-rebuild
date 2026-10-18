# Ordinary-card bridge, explicit neutral v2 copy

New independent copies; frozen originals and original saves remain unchanged.
No new license grant. The pure bridge implementation and synthetic test are exact
copies. The header explicitly includes v2. Native glue changes only the neutral
backend/Lifetime include, common top-level CallbackScope and audit environment
name `SRW_SFC_PROFILE_OUTCOME_AUDIT`. `verify_migration.py` enforces this complete
allowlist. The card bridge never bootstraps or owns a second Session.

`SRW_SFC_CARD_BRIDGE=ordinary_sys_v1` retains the existing opt-in. Actual VM before/
after seams, SYS apply-versus-completion distinction, written-before-Save-ack,
cache invalidation, active battle/card exclusion and full-ring invariance checks
remain. Internal backend/invalidation exports borrow the current neutral callback
lease; standalone or cross-thread callbacks cannot bypass that exclusion.

`run_tests.sh` runs the retained 12,694 pure and 438 native-glue stub checks per
mode using original BOOT only; no save/card file or generated game code executes.
This is a host migration result. Actual normal Save/CONTINUE in the new neutral
binary remains a separate parent validation. Full production source/header pins
and the exact unchanged generated VM seam recipe live in the neutral module.
