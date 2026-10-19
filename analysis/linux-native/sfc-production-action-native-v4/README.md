# Ordinary movement pending probe: retained run004 failure

Private prototype report; no new license grant. Native-ready remains false.

The v4 binary passed its four-TU build and original-input readback. A cold boot
using the existing private test root reserved generation 4 without entropy. A
copied ordinary SYS test card loaded through CONTINUE. No PST was used.

Ordinary UI operations selected Gundam, opened its first menu, chose Move, and
moved the destination cursor five tiles upward into the displayed green range.
The screenshots show the original movement-range and destination-cursor screens.
The following ordinary confirmation input caused exit 86 with the existing fixed
classification `action-dispatch / result; no fallback`. No second-menu, movement
completion, weapon-pending or confirmation-pending success is claimed.

The single action candidate had been created. Publication and completed-battle
counts remained zero. Ring equality was checked at card completion and candidate
creation. The rejection exit did not emit a successful process-exit ring check;
that result is therefore unverified. Source inputs and source cards remained
unchanged. No ordinary Save command or battle confirmation was sent.

The fixed error identifies the host action recognizer rather than the card state
machine. It does not identify a specific VM command or failing field: the existing
result category covers return and movement-postcondition checks. The last screen
and input only bound the failure to continuation after movement confirmation.
No guest values or additional runtime observation were recorded to narrow it.
Static original-source and synthetic handler-effect analysis is the next step;
this failure does not justify ignoring fields or weakening actor ownership.

The implementation uses original PS1 movement/cost and does not claim final SFC
movement fidelity. The harness was not a controlled performance benchmark.
Private run004 screens, controls and the complete original log are retained at
their original location. This public report contains no copied game/save bytes,
seed values or screenshots.
