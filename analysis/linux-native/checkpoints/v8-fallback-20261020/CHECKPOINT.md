# V8 fallback checkpoint: incomplete, 2026-10-20 09:37 UTC

This is preservation only. No implementation change, build, game run, or regression rerun was performed while creating this checkpoint.

## Baseline and restore
The evaluated v6 baseline remains at commit d56fe79e7a9f3ed522d3201d031a4491239ef6f4. Existing canonical source paths are intentionally unchanged by this checkpoint. The overlay contains nine exact candidate files, with repository-relative paths retained. To reconstruct the v8 candidate, use an isolated copy of that base commit and copy overlay/ over its root. Do not apply it to the evaluated baseline in place. Read manifest.json for exact blob identities.

## Evidence and unresolved gaps
- Candidate binary: ps1-map-presentation-v8-fallback-o2, SHA256 ebd084a1a5a6e0ef504b80b76d9817f02118860c7dd2ff77b010dfba2bf16f6f.
- Existing host logs report 6412 binding checks and metadata lease tests passed. FALLBACK_PLAN records 3826 state-machine assertions in five configurations; not rerun here.
- run057 unsupported evade -> original animation -> next Square -> numeric MAP presentation: input_accept, confirmed, calculation, branch_accept and commit_complete each reach 2; token_failure=none. completed remains 1. Final experience display does not prove the second battle returned to controllable MAP.
- pair-regression.json: six comparison categories true.
- lethal-regression.json: actors=false; money, money_aggregate, experience_aggregate, action_resource_byte and immutable_results=true. VM positions differ. Timing mismatch versus a genuine state problem is unresolved. Do not call this regression passed.
- run060 guard: exit.json returncode=0, MAP presentation and metadata restoration recorded, but run060.log also reports "emu busy or frozen". Exit zero is not proof of continued controllability.
- Read-only checkpoint inspection could see only its own isolated process namespace; global absence of runtime processes was not established.
- v8 is an unfinished candidate, not an evaluated replacement for v6. General battle compatibility, complete regression, subsequent input, physical audio/controller and ARM integration remain unproven.

## Private restore archive
The companion private Drive archive retains run054 through run060, fallback logs/comparisons, candidate binary, and the two candidate source directories. It excludes original ROM/disc/BIOS images. An existing authorized private source/ROM environment and the baseline dependencies are still needed for execution. Archive hash verification is a storage check, not a fresh-machine gameplay test.

No automatic execution is requested by these notes. Any continuation must use current user authorization and preserve original ROMs/saves.
