# Post-restoration fade source design, v1

This frozen unit closes the copied helper's source identity and independently derives the finite fade arithmetic. It does not implement a retiming change.

- BOOT entry copies a 400-byte carrier to the fade helper's execution region.
- The ordinary initializer is 256, script step is 12, and the final positive palette pass is 4. Earlier preliminary 128/120 candidates were incorrect and are not implemented.
- Exhaustive synthetic evaluation of the original pure arithmetic on all 65,536 colors at both source-derived endpoint amounts passed 131,072 checks. No running game or saved-state observation was used.
- A step of 252 is only an algebraic candidate: one positive pass at 4, with at most 20 removed local pending opportunities. Those counts are neither physical frames nor measured seconds.
- The restored map enables a frame-dependent canonical-palette writer. Its state and consumers are not proved equivalent across removed opportunities. The terminal upload also includes the derived palette. Runtime-ready remains false.
- Actual immediate/pending behavior is a separate authorized, fixed-category host count investigation. The counts cannot establish live palette invariance or authenticate a second-level implementation by themselves.

`postrestore-overlay-provenance.md` contains the complete effect and remaining-ownership contract. `check_source_model.py` reads the privately held pinned image and publishes only hashes, derived arithmetic, and test outcomes. It contains no original image or asset bytes.

Recheck from the project root:

```
python public/visual-skip-postrestore-fade-design-v1/check_source_model.py
```

The generated JSON should match its frozen manifest hash. No production retiming, runtime code change, new guest observation, or performance conclusion is part of this package.
