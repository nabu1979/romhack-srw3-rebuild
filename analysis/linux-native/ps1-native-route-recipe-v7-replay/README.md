# Deterministic input test integration

Private test build. Same native binding v7, input adapter and original game
insertions. Only the host debug controller scheduler adds an opt-in on_load
queue arm. Default game execution is unchanged. No RAM, RNG or result writes.

Use ps1-input-replay-v1/prepare.py first. This is a test aid, not a product
feature or a claim of deterministic game results.
