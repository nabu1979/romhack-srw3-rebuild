# Face residency — known unit window

Extends the fixed robot/image/music resident design to the same window's P_FACE
load/draw pair, not every portrait caller or the entire catalog. Existing image
sources and previous private cores/media remain unchanged.

- Original calls `9910C`/`99084` are adapted. Namespace 3 keys include face ID and
  actual selected subimage 0..3, count1, normalizer version1. Initial scope is
  original face buffer index0 (`801C0000`); other buffer indices stay original.
- Face uses the same original normalizer as robot, but may select a nonzero start
  and retry start0. Successful cold fallback publishes only its actual start0 key,
  never marks another subimage normalized. A normalized hit never re-enters decode.
- The original mode5 read must complete with the same job/generation and positive
  length. The existing five allocator observers are reused. Current selected pilot
  face ID is checked at draw. Hit admission failure explicitly rereads current face
  into its own buffer, preserving robot `801C8000`; failed/empty read draws nothing.
- Descriptor/pixel/palette conversion is retained on cold loads and omitted only
  for the matching normalized hit. Placement, palette destination copy, packets,
  VRAM transfer and DrawSync remain original. Publish/release follow that fence.
- Face, robot and music own separate generation handles in the same 5MiB pool.

Focused synthetic emitted-MIPS evidence covers face A-B-A, different start keys,
selected start1 original output equality, missing subimage→fallback0, failure and
robot/music pin/buffer preservation. Original normalizer/palette instructions are
compared against the clone; decoder/GPU/CD calls are stubs, not real game execution.
No real assets were decoded and no speed, display or audio result is claimed.

`component.py` emits parts and five preimage-checked hooks for the single final
music linker. It does not write a core/media. Derived normalizer bytes remain
private. Final linker must initialize adapter/bridge state before hook publication,
check all part/external-region nonoverlaps, and retain previous features.
