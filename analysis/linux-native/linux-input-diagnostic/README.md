# Fixed-exchange Linux input association

2026-10-18. Explicit user approval1792316636.500509 permitted a new single-shot input diagnostic in the Linux prototype. The old Redux wrapper/callback experiment remains stopped; none of its code was executed.

## Mechanism

The private generated shard136 was backed up and given one direct call to the original host helper association_once.h, immediately before the existing CPS transfer from800949F8 to8009510C. No generated game C is included here. The helper calls memory_get_ram_ptr once, treats that pointer as const, uses checked little-endian reads within2MiB RAM, and logs selected scalar fields to stderr. A host static guard allows one invocation per process. It neither calls a guest builder/RNG/helper nor changes guest registers, RAM, results, scheduler counters or callbacks. It does add host logging time; this is not a performance benchmark.

The normal software-renderer x86-64 executable loaded a COPY of existing development state7 and received the same five-frame confirmation input as the prior fixed-battle test. Existing runtime control was used only for loading that copy, normal pad input, screenshot/status and exit. No new breakpoint, callback replacement or memory-debug query was used for this association.

## Result

At i0/j1:
- Enemy map62 at3,19: PS1 robot224, pilot322, level4, morale100, selected weapon slot1→ID825.
- GM map7 at3,20: PS1 robot211, pilot170, level2, morale100, selected weapon slot2→ID784.
- Both linked-unit bytes wereFF; stack argument8 wasFF.
- Existing SFC-ID proposals contain these tuples. Pilot322 still has two documented SFC aliases161/169; observing its PS1 ID does not choose between them.
- Effective PS1 weapon powers500/420 are recorded solely to check routing. They are not substituted for SFC weapon base values.

association.log contains these new observations. The field labelled unit_flags is the complete first unit word, which ALSO contains coordinate/row bits; it is not a fully decoded status enum. No assumption of neutral state is made.

This closes current actor/selected-weapon association for one observed call. It does not establish every exchange's lifetime, all status/terrain mapping, SFC integration, full-state equality or animation skip.

## Observable battle outcome

At frame40 screenshot enemy474/800 and GM564/900 matched the prior uninjected native and ARM runs. At frame70 the next enemy prompt retained GM564/900. The process exited0 after quit. This checks visible HP and forward progress, not complete hidden state identity.
