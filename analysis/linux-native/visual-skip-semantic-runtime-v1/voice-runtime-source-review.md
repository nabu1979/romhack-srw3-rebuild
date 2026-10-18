# Original runtime CD audio retirement

2026-10-18. Source-only inspection of the exact CD/SPU translation units retained
by semantic native v10. This introduces no reset, command, capture or guest run.
`voice-runtime-source-validation.json` records the source and object identities.

The v10 object map retains the CD object built from
`private/visual-cd-wait-native-v1/runtime/src/cdrom.c` and the original `spu.c`
object. Their current source hashes match the frozen CD-wait-v3 build plan;
the actual object hashes match both that map and v10's protected object inputs.
This establishes the relevant reused source/object lineage, not a new full
system-toolchain attestation.

In the original CD handler, both Stop08 and Pause09 perform, in order:

1. Stop future read-sector scheduling and clear pending data-ready delivery.
2. Stop CDDA scheduling and discard its pending end report.
3. Reset the XA decoder history.
4. Invoke the existing `spu_cd_audio_reset`, clearing the CD input ring and its
   read/write positions and frame count.
5. Emit the ordinary command acknowledgment and schedule the ordinary later
   completion interrupt.

The existing SPU reset here is limited to its CD input ring. It does not reset
all SPU voices, the normal SEQ/VAB BGM owner, or that BGM's valid envelope state.
It is an effect of the guest's original CD command, not a new shortcut inserted
by the feature. No voice request or canonical sample is discarded by the new
adapter.

This is the relevant distinction from host presentation/audio suppression:
normal host output flush disposes of already generated output, while an original
CD Pause/Stop also prevents new CD frames and clears canonical pending CD input.
Proving that a particular game voice reaches the original command and completes
its ordinary wait is still necessary. The game0D consumer review supplies that
separate causal obligation; this note alone does not certify a voice lifecycle.
BGM playback is not required to become globally silent.
