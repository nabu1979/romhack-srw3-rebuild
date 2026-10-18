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

## Existing Linux state7, read offline

The pre-existing copied state e72ae7e3... was parsed using the approved runtime's boot_state.c wire layout: nine little-endian header words, 16-byte section headers, RAM tag2, optional zlib flag1. The new reader checks version9, sizes, RAM length, trailing data and source hash before/after. It neither loads a game nor obtains new runtime state. The full state/RAM are not published.

At this earlier pre-confirmation moment, both actors had zero mech stages, parts and variant; status upper16 was zero. Both were movement1/tile24 with global byte41 decimal (0x29, low mode9). The enemy selected weapon had upgrade3 and GM weapon0. This confirms that excluding enemy weapon upgrades matters in this fixture. ID/level/morale/coordinates agree with the later once-recorded call; unrecorded later fields are not presumed unchanged. Active shield skill and final-result gates remain separate.

The new reader produces identical output under Python normal and -O modes; five malformed cases (empty, truncated section list, bad magic, unsupported version, trailing bytes) were rejected under -O. Its diagnostics are bounded to this state format, not a general savestate migration utility.

After the one approved run, the instrumentation call was removed from private generated source and the normal x86 ELF rebuilt to its original SHA256 627bce82ac0dc6928d1bf4eb2105a7d999d064638eb94b6d1e5cd07757aa4155. The diagnostic binary is retained privately as evidence, not used for ongoing logging.
