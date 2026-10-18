#pragma once
// Authored test stubs. None of these declarations certify production admission.
namespace adapter_fixture {
extern bool allow_certificate;
extern bool metadata_ok;
extern bool sdk_ok;
extern bool allow_second_audio;
extern bool allow_terminal_audio;
extern unsigned certificate_calls;
extern unsigned second_audio_calls;
extern unsigned terminal_audio_calls;
inline bool certificate() noexcept { ++certificate_calls; return allow_certificate; }
inline bool second_audio() noexcept { ++second_audio_calls; return allow_second_audio; }
inline bool terminal_audio() noexcept { ++terminal_audio_calls; return allow_terminal_audio; }
}
