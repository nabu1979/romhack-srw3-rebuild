# Fixed-frame ordinary controller test

Private authored test aid. No new third-party license grant. Existing upstream
notices are retained in the generated private source.

The earlier real-time two-second delay did not align guest input frames. A
normal and Square comparison differed in target HP and morale, so it cannot
establish result equivalence. This aid queues the existing normal pad route
before loading the same unchanged test snapshot. The successful-load callback
arms that queue; the original frame-sampling getter consumes 120 release
frames, one button frame, then release. No guest RAM, RNG, CPU state or battle
result is edited by this aid. It does not pause, single-step, trace or add guest
observation sites. The source input SHA is checked before applying the recipe.

The new on_load option defaults to zero. Clear/stop cancel an armed route;
append rejects both running and armed routes. Failed loads do not activate it.
One successful load consumes the arm, so a later load cannot replay it again
without a new explicit arm. The old route body and normal sampling are retained.

prepare.py writes only private/input-replay-v1. A dedicated test target uses
that generated debug_server.c instead of the unchanged earlier host source.
trial.py uses only normal pad-route, savestate, screenshot and quit commands.
Reported time is from the load request, not the button event and not a product
latency claim. A map image is followed by five seconds of normal execution
before a separate test snapshot is saved. Static post-state comparison is
required. A post-commit guard failure stays recorded even if the original game
continues to the map; it does not become a verified complete ownership path.
