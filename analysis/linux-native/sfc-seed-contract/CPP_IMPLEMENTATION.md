# Explicit-input C++ reset initializer

The bounded reset arithmetic in README.md is also implemented in reset_seed.hpp/.cpp for the Linux build. It uses the already tested sfc_resolution::step_rng rather than creating another ring generator. There is no platform entropy, SRAM write, file access or game hook.

Input requires the explicit verified_hardware_reset_path profile, a wide seed field and three 64-element wide table arrays. All word values are checked before narrowing. Unknown profile or any value above65535 rejects with the complete result object unchanged. Caller authentication of table identity remains separate.

The first row starts carry1 and subsequent rows carry0; each of three additions chains carry. Exactly256 warmup draws follow. Result exposes the prepared words, final ring/pointer and final seed value. It does not persist the seed or model later busy-loop seed increments, normal loads, new campaign or SRAM-format validation. The API has no recommended/default seed selection.

## Tests

Run sh run_cpp_tests.sh. The20 golden cases are synthetic values from the independently written Python scalar model; regenerate with python3 -B generate_synthetic_vectors.py. No original ROM table or extracted game code is embedded.

Native O0, O2 and ASan+UBSan plus aarch64 GCC14.2/QEMU user10.0.13 each pass1372 checks. Coverage includes20 synthetic complete reset vectors,582 invalid profile/seed/table calls with byte-for-byte unchanged output, first-row versus later carry distinction, and chained-carry overflow. The Python model's own12-test suite is separate. Neither test set is original CPU execution or game/save lifecycle validation.

LeakSanitizer alone is disabled for the executor's ptrace constraint; AddressSanitizer and UBSan remain enabled. Logs and cpp-validation.json record exact sources and counts. Handheld hardware has not been exercised.
