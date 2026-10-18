# First installed semantic-tape trial: original voice retained

All three sequential native trials passed on one binary, with the same copied
slot7 and old-SFC ordinary_hits packet. The original configuration was kept.

- Normal: no visual lease or semantic write, original animation displayed,
  SFC publications 325/357, one commit, next prompt and exit0.
- Square, semantic enabled: installed -> second-resource-ready -> restored ->
  audio-cleanup -> normal-terminal. Visual begin1/end1/cancel0. Present sequence1
  remained pending during the scope and advanced to2 on normal release.
- Square, semantic disabled: original script ran under output suppression,
  begin1/end1/cancel0, same SFC publications/commit and normal presentation.

The successful short-tape interval was 4.792s wall / 4.87s process CPU. The
same-binary semantic-off interval was 6.542s / 6.61s. This one sequential pair
was approximately 1.75s, or27%, shorter. Start/end are host-observed scope
boundaries with50ms/100ms polling, including resumed presentation; CPU includes
all process threads at10ms tick resolution. These are experimental fixed-trial
measurements, not a portable or statistical speed guarantee. The remaining
approximately4.8s is still substantial.

Before images were entirely equal. The next prompt's HP/EN/text and menu
rectangles matched pixel-for-pixel across all three runs. Whole completion
images were not equal: the difference was confined to the animated ship region.
The images remain private. No all-RAM, all-device-state or FX-RNG equivalence is
claimed. All three processes exited0 without forced termination; the existing
quit response raced with exit and reported busy/frozen, so no affirmative quit
acknowledgment is claimed.

The original voice producer, CD/XA service, countdown and original61/09 waits
were retained. Source proof connects normal voice completion to original Pause
processing; the actual second-resource, restoration and terminal audio guards
all passed. Normal BGM did not have to be silent. No new CD/SPU reset, fabricated
voice completion or setting change was used. The dummy audio backend means
listening quality remains unverified, and no canonical device-state capture was
added.

1121 protected build/source/object/resource inputs were rehashed after the
trials and remained unchanged. The detailed fixed scalar evidence and private
file hashes are in native-validation.json. The previously frozen code manifest
remains unchanged; this result is an additional publication unit.

## Small next step

Do not infer a CPU breakdown from the reduced wait-application count
(130305 to96730). The retained original text/voice waits and finite palette
loops are still explicit on the shortened route. The process CPU/wall ratio
near1 suggests that further shortening needs less emulated work, rather than
merely disabling another host sleep. It does not identify which retained wait
is dominant. The next useful source review is to distinguish essential voice
completion and resource publication from presentation-only palette/delay work.
Any further replacement needs its own ownership and terminal-state proof;
voice settings, device processing and completion guards must remain intact.
