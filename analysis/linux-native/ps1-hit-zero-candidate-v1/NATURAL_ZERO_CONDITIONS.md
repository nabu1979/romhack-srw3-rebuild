# Static hit-zero feasibility; no new gameplay observation

Source: preserved generated SLPS_025.30_full_137.c, approved UI integration input.

The unsigned (damage-1)<9 test at800955CC..DC clamps1..9 to10 but leaves0 unchanged. The threshold path80097CEC supplies a valid threshold; damage <= returned_value>>4 reaches80095428, sets damage0 and clears0x0040, without clearing hit0x0002. Thresholds800/1500/2000 occur in the inspected helper. Auxiliary result bytes+26/+27 also classify the effect; this is not evidence that every such result uses the ordinary hit renderer.

A separate attacker attribute+8 mask0x00400000 and parameter-derived halfword comparison at+18 enable the HP10-preservation path8009563C..5C. TargetHP1..10 can yield damage0 while retaining hit. Later avoidance logic800955BC can still clear hit; those outcomes are not hit-zero.

Not established: whether base calculation8007B598 can produce0 from ordinary low power alone, or whether any preserved natural battle state contains the required actors/conditions. No state/result modification, random search, new gameplay execution or field-wide inventory was performed for this check. Runtime candidate acceptance remains pending a natural fixture.
