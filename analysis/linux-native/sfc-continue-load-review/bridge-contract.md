# Minimal future SYS-CONTINUE lease connection

## Scope and status

This is an unconnected source-qualified design for the ordinary SYS caller in
the pinned UI BOOT. It does not broaden the fixed battle profile, make an
unsupported encounter fall back to PS1 arithmetic, or turn snapshot restore
into a release requirement. The existing snapshot/rewind blocks stay in place.
No runtime hook is installed by this directory.

The owner/RNG obligations are narrowly:

1. Distinguish staged read, progress replacement and a cancelled no-apply path.
2. Prevent a battle transaction from entering while progress is being replaced
   or rebuilt.
3. Resume admission only at the ordinary map-input boundary belonging to this
   completed load, after invalidating progress-derived host caches.

Full asset/decompressor correctness is a separate original-game issue. Its
proof is not an additional requirement to preserve Session RNG ownership.
Original map-return UI controls remain useful evidence of normal operation.

## Minimal bridge sequence

The existing VM starts pre-dispatch at `80069AD4`, executes the primary-handler
`jalr` at `80069AEC`, and receives the result at `80069AF4`. Its operand pointer is `8013BF78`; the VM return-stack depth is
`8013BF98`, with entries at `80150D08`. A future bridge can use these already
identified functional dispatch seams instead of a new observation/logging
system. Source preparation must identify every overlapping emitted occurrence
and preserve the original copied-code dispatch behavior.

### 1. Reserve before entering the SYS caller

At opcode address `80016DB0`, validate opcode 05, relative target `8001699D`,
return address `80016DB3`, source identity, owner idle and a stable VM stack
prefix. Do not assume ambient depth zero from a static script address. Record
the actual prefix and depth, boot identity, operation serial, current progress
generation and an opaque `Owner::begin_card(load)` ticket.

This consumes no Session RNG draw and performs no reseed. While the lease is
held, `Owner::prepare` rejects. A production bridge must also route every
unsupported battle-entry attempt into its existing fail-closed path rather
than allowing original PS1 resolution to continue behind the owner's back.

### 2. Record replacement at the real apply result

Require the validated SYS read at `80016A0F` and the exact subsequent mode-0
apply at `80016A16`. Bind each result to the actual pending handler call and
same VM prefix, not a polled register value. After apply returns `6004`, mark
`progress_replaced / rebuilding` immediately. Hide/invalidate all host caches
whose values came from the old units, pilots, robots, ammo, scenario, flags or
configuration. Immutable authenticated source tables and the Session RNG remain.

The current reusable owner increments its progress generation at successful
`finish_card`. The bridge must keep caches unusable during this intervening
lease. An error after apply cannot call `finish_card(false)` or report the old
progress intact: the original game has already replaced it. Stop with that
explicit replaced-state status if a guarded path is violated.

### 3. Follow the original rebuild route

The verified outer script edges are:

- `16DB8`: BF/01 loads the scenario selected by live progress byte +12 hex.
- `16DBA`: call `16E09`, which is an immediate return opcode, not a loader.
- `16DBD`: 32-bit relative call `137DE`, return `16DC2`.
- `16DC2`: render control 82/01/00.
- `16DC5`: call `164D0`, return `16DC8`.
- `16DC8`: jump to the resumed-map entry `10B8D`.
- `10B8D`: writes logical 1, runs audio/render/input/map helpers; the jump at
  `10B9C` bypasses the new-map logical-0 write at `10B9F`.
- `10BB9`: result-1 branch goes to `10CF9`; result 0 instead enters a different
  new-map initialization path and cannot be accepted as the same certificate.
- `10CF9`: calls `12DBA`; then cursor/render update, a one-frame wait and 84/00.
- `10D04`: normal map input 52/00, mode 1, mask 7F. Release before this handler
  consumes the first new input, only after the same-load lineage is satisfied.

A release certificate must include the matching stack returns, exact final
operand/opcode, no intervening owner/battle admission, source unchanged, cache
invalidation completed and the still-current card ticket. Then call
`finish_card(ticket, true)` once, obtaining the new progress generation before
new exchange admission. It neither restores nor advances the RNG ring.

### 4. Cancel only a proven no-apply path

For the documented Cross/semantic-no dialog route, require that no apply or
other progress-mutating system-creation branch occurred in this lease and that
the original caller returns to the expected zero-result branch. Only then call
`finish_card(ticket, false)`. It retains the progress generation and RNG.
Unrecognized paths are not classified from a boolean result alone.

## Finite remaining source/connection obligations

There is no live release implementation yet. The remaining work can be bounded
without auditing every decoder or device:

1. **Dispatch lineage:** map the two VM seams above into the exact staged native
   source used by the selected product binary. Capture before-call identity and
   associate the return once; pin all overlapping emitted entries. Handle yield
   and copied UI trampolines without treating repeated pre-dispatch as a second
   operation. No guest log is needed for the production state machine.
2. **Battle exclusion:** primary opcode 89 selects `800934F4`, with the existing
   fixed-profile admission/commit table entries `8009426C` and `800957A8` at
   `80122770/74`. The straight-line rebuild scripts contain no battle opcode.
   That script fact is not a transitive proof about all native callbacks.
   The bridge must retain a card-active guard at every already owned battle
   entry. A pending unexpected entry must halt before battle effects; it must
   not consume the card lease or invoke PS1 fallback.
3. **Native helper/callback closure:** the bounded script roots still needing a
   complete control-flow certificate are `137DE`, conditional `164D0`, and
   conditional `12DBA`. Known dispatch families are 80/81/82/83/84/85,
   90/91/92, C0/F0/F1, plus normal frame callbacks during yielding waits.
   The title A2/04 route removes menu callback 15 before the root selection;
   this closes that particular stale-menu callback, not all callbacks.
   The known candidate end must not be widened to an arbitrary appearance of
   `10D04` or to a stale logical-1 flag. The existing map-input controls can
   confirm practical return while this static proof is completed.
4. **Cache publication:** identify the actual product host caches, invalidate
   at apply, and bind any regenerated cache to the resulting progress generation.
   Do not merely reset the old single-use trial guard. The current reusable
   owner blocks prepare under the lease and has no product callback connection.
5. **Harness consistency:** a PST restoring BIOS/card caches must be paired
   with compatible copied ordinary cards. The run006 mismatch demonstrated why
   an unrelated blank card is not a valid save control. Product cold boot/card
   reload itself remains the ordinary original-game mechanism.

## Asset facts retained separately

- `BF/01 -> 800BA2B0 -> 800B2198 -> 80058FE8` reads the scenario archive.
  `80058FE8` uses synchronous reader/decompress helper `80058724` here.
  BA2B0 overwrites the returned status with script advance `6001`.
- `81/1B mode2 -> 800A59E0 -> 8005865C` enqueues the map texture asset.
  Its allocation return is not used by that script handler.
- `7A/01 -> 800DDB90` waits for loader pending-count zero and loader state 2;
  it is the original sequencing barrier before `81/1B mode1` GPU upload.
  It is not an independent file-integrity or individual-job success validator.
- Worker `80059D3C` calls `80054538` for decompression. The latter returns the
  produced byte count, not a documented error code. Lack of a return-value
  check does not establish a swallowed decode error.
- The UI BOOT has copied helper carriers `[8013C080,8013C800)` and
  `[8013BE70,8013C000)`. Preserve and authenticate them; do not analyze the
  unmodified stock helper in their place.

These are useful limitations of a display/rebuild success claim. They are not
new mandatory decoder-quality gates on an otherwise proven owner/RNG lease
release at ordinary map input.
