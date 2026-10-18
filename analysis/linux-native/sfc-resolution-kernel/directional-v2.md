# Directional critical-bit projection, v2

2026-10-18. This adds an opt-in input profile and encoding. Legacy profile1
still requires its original raw-word encoding and still rejects every nonzero
defender flag. Existing native binaries and their source snapshots are unchanged.

Profile2 requires sfc_status_and_critical_bit_projection_v2. Status fields remain
raw SFC words; the historically named *_raw_flags fields contain an explicitly
qualified critical bit0100 projection in this profile. They are not full raw
actor flag words. In particular the known enemy initial full word0140 is not
misrepresented as0100. Unsupported effects and current role continuity must be
proved separately before projection; this is not a mask-to-neutral fallback.

Both projected fields accept only0 or0100. Only attacker0100 halves critical
delta. Defender0100 is accepted and ignored in that direction, exactly as the
source critical routines. Their actor roles reverse for counter calculation.
No RNG changes or extra draws are introduced. No live-game integration is proved.

Source SHA256 1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34.
Reviewed half-open instruction spans:
- Primary02DAD4..02DB24, file015AD4,80bytes: b9f0f2dfb1336330bb2ec407ca9f8fb157c072143cb7676e5de0980b7a21ddf7
- Counter02DC4A..02DC9A, file015C4A,80bytes: bb4fdc4098bc2910b4e8c56d14e9948f679483f7d666dc0a73cea8c20682a4c0
- RNG00ADCF..00AE2F, file002DCF,96bytes: b5f38bfbcb178b12b0936b2f2fabcf5ceec53b27bc6609e43dca7040d52505d8

The new differential test varies hit0..255, attacker critical bit and all even
ring pointers, comparing every semantic result field and exact RNG to the legacy
calculation. Fifteen unsupported defender bits reject atomically. Legacy tests
and saved vectors remain; unknown profile test2 moved to3 because2 is now named.
O0/O2/ASan+UBSan each pass12097760 checks. Existing recipe hash gates are not
silently updated: old recipes require their recorded source revision/snapshot.
