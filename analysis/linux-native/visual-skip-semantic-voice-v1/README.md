# Original voiced-text support, isolated v1

2026-10-18. This revision extends the timer-only semantic-tape prototype with
explicit original XA voice qualification. The v10 binary, sources and its
pre-write refusal trials are preserved. No voice configuration is changed.
Build and pure-test results are separate from native acceptance. Native trial
evidence is published in the separate result document after completion.

## Preserved voice and completion contract

The unchanged producer selects the user's original timer/voice branch. Its
voice path sends scalar ID/selector commands into the original ring and fixed
CD request slots. It retains neither replacement-main addresses nor SEQ/VAB
handles. The original text renderer, frame countdown, CD/XA processing,
80 -> 1C -> FF order, and original 61/09 completion wait remain in place.

The finite admitted producer bound is at most 12 entry-active records plus
four starts of at most 12 records plus two bank-reload commands: 62 attempts
from an empty ring whose refusal count is 63. This bound depends on the
existing finite task/VM/callback/writer contract. It does not cover arbitrary
callbacks or new text starts. The consumer-only fixed-call closure contains
no upstream enqueue. A failed request allocation retries the same head.

For a normally completed real voice request, the game issues Mute and then
Pause before retiring the request. The retained frame scheduler decrements
the original voice timer. The linked runtime's existing Pause processing
stops CD read/play scheduling, resets XA decoding and clears canonical CD
input PCM. This is the ordinary command's effect, not a new skip reset.
The game's ignored SDK return does not bypass its command-register write.
Ordinary device service/progress remains the same environmental premise as
normal voice playback; no device-fault completion guarantee is claimed.

The final 61/09 is after the text terminator and before each side's helper-9
teardown. Original 70/0F subsequently stops/closes tracked SFX and unloads the
animation's banks. Valid SEQ/VAB BGM and ADSR tails may continue. Global BGM
silence is not an acceptance condition. The later 89/05 global ring/CD quiet
check remains a conservative isolated fail-stop policy, not a universally
proved postcondition for arbitrary map-side activity.

Source reviews are in the sibling semantic-runtime-v1 directory:
voice-text-source-review.md, voice-resource-source-review.md and
voice-runtime-source-review.md. They document the unchanged device premise,
exact request ownership, the private file-cache owner, and the 32 dispatch
words plus 48 source-stable SDK fields. No extra cached-file-location guard
is required: those scalar CD-owned fields do not alias either replaced span.

## Read-only qualification and explicit admission

voice_guard.hpp/.cpp inspect only the four bounded text streams and their
original configuration. For records choosing the actual voice branch they:

- Authenticate the original count, both ID boundaries and the full selected
  five-byte-row group, using the same current view as the Reader.
- Require a first selector match and source-proved arithmetic bounds.
- Validate exactly 48 immutable SDK command/MMIO words. Mutable command,
  response, status, cached file-location and playback fields are not frozen.

Timer-only records require no extra voice metadata or SDK reads. Invalid
voice IDs, empty groups and unmatched selectors are conservatively refused,
although the original consumer would dequeue such a no-request command.
This narrower initial profile does not alter those original no-op outcomes.
No claim of general production voice coverage is made.

The new audio Proofs member defaults false. Only successful new qualification
under the existing owner/source/task/finite-producer certificate supplies it.
The old future_voice predicate changes solely by requiring that explicit
proof before accepting a voice record. Every other old guard, its order and
its failure result remain intact. Extra private exact service-table checks
are included in static_data, also retaining their identity during installation.
The unchanged source writer closure preserves the authenticated text metadata
and SDK fields through both original lookups; a successful entry check does
not authorize an unclassified writer.

After the first script write, ownership failure still stops dispatch with
exit 78. There is no partial-write fallback to the original animation.
Second-bank, restored-main and terminal-audio checks remain unchanged.

## Isolated preparation and build

The hashchecked source input is private/visual-skip-semantic-prepared-v9,
the exact source set used by timer-only native v10. The preparer changes
only audio_guard.hpp/.cpp, semantic_runtime.cpp and the appended private
expected_metadata.hpp tables; it adds voice_guard.hpp/.cpp. All game bytes
remain private. Original shards and original source files are unchanged.

Commands, from the repository root:

```
python3 public/visual-skip-semantic-voice-v1/verify_sources.py
python3 public/visual-skip-semantic-voice-v1/prepare_runtime.py \
  --output "$PWD/private/visual-skip-semantic-voice-prepared-v1"
python3 public/visual-skip-semantic-voice-v1/build_o2.py \
  --prepared "$PWD/private/visual-skip-semantic-voice-prepared-v1" \
  --output "$PWD/private/visual-skip-semantic-voice-native-o2-v1"
```

Outputs must be fresh. The four rebuilt TUs are semantic_runtime.cpp,
audio_guard.cpp, resource_guard.cpp and new voice_guard.cpp. resource_guard
is rebuilt because it includes the extended audio header. The only other
consumer is the rebuilt adapter via the unchanged private resource catalog.
465 old objects are reused exactly; 469 are linked. This is a bounded local
build with protected source/object/resource hashes, not a hermetic toolchain.
The resulting binary SHA-256 is
098341973ed5a702039f0f35f56fe017516cb7fbdc4a388c8cbe837984258aa2.

## Validation scope

- Pure voice guard: 840 assertions in each of debug, O2, O2+NDEBUG and combined
  ASan/UBSan. The host's ptrace isolation prevents LeakSanitizer; leak checking
  is disabled while address/undefined-behavior checks remain enabled.
- Existing audio guard suite: old/new default-proof results and read-call
  fingerprints match in five compiler/sanitizer configurations. Explicit
  voice proof does not bypass the other eleven proof obligations or guards.
- Source verification checks all 48 words against the pinned BOOT and validates
  all source voice-row/index bounds. No live/saved RAM is used by that verifier.
- Native harness uses only the existing controls, host lifecycle labels,
  host CPU endpoints, presented images and existing fixed SFC result records.
  Original slot7/RNG/profile/binaries are preserved; only a copied profile has
  overlay_cache=false. Unconverted CPS/interpreter execution remains present.

The native run and comparison evidence will be recorded separately. No new
guest value, input, address, register or PC logger is introduced. Listening
quality remains unverified under the dummy audio backend.
