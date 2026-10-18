// SPDX-License-Identifier: MIT
// Self-authored runtime stubs. No real game files, state, or source fixtures.
#include "cpu_state.h"
#include <array>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace {
std::array<unsigned char, 0x200000> ram{};
unsigned callbacks = 0;
int save_blocked = 0, rewind_blocked = 0;
void runtime_callback() {
    ++callbacks;
    // All cases in this harness must finish before any runtime callback.
    // _Exit gives the subprocess driver an unambiguous assertion on fail-stop
    // paths too, where destructors and end-of-main checks cannot execute.
    std::fputs("unexpected runtime callback\n", stderr);
    std::_Exit(91);
}
}

extern "C" {
int g_psx_precise_slice = 0, g_ls_mode = 0, g_ls_replay_active = 0;
volatile int g_ds_recording = 0;
int g_dma_exec_depth = 0, g_psx_render_pass_active = 0;
void (*g_overlay_flush_pending_cycles)(void) = nullptr;
unsigned char* memory_get_ram_ptr(void) { runtime_callback(); return ram.data(); }
unsigned memory_get_ram_bytes(void) { runtime_callback(); return ram.size(); }
int dirty_ram_text_image_registered(void) { runtime_callback(); return 1; }
int dirty_ram_text_native_ok_ranges(const unsigned*, unsigned) { runtime_callback(); return 1; }
void dirty_ram_span_get(unsigned* lo, unsigned* hi) { runtime_callback(); *lo = *hi = 0; }
void psx_write_half(unsigned address, unsigned short value) {
    runtime_callback();
    assert(address >= 0x80000000u && address <= 0x801ffffeu);
    const auto offset = address - 0x80000000u;
    ram[offset] = static_cast<unsigned char>(value);
    ram[offset + 1] = static_cast<unsigned char>(value >> 8);
}
int psx_get_in_exception(void) { runtime_callback(); return 0; }
void psx_mod_set_savestate_blocked(int value) { runtime_callback(); save_blocked = value; }
void psx_mod_set_rewind_blocked(int value) { runtime_callback(); rewind_blocked = value; }
int savestate_title_blocked(void) { runtime_callback(); return save_blocked; }
int psx_rewind_title_blocked(void) { runtime_callback(); return rewind_blocked; }
int psx_rewind_is_open(void) { runtime_callback(); return 0; }
int srw_sfc_owned_admit(CPUState*) noexcept;
int srw_sfc_owned_evasion(CPUState*) noexcept;
int srw_sfc_owned_barrier(CPUState*) noexcept;
int srw_sfc_owned_publish(CPUState*) noexcept;
int srw_sfc_owned_commit_enter(CPUState*) noexcept;
int srw_sfc_owned_commit_finish(CPUState*, unsigned) noexcept;
}
static int finish_hook(CPUState* cpu) noexcept { return srw_sfc_owned_commit_finish(cpu,0x800c1234u); }

int main(int argc, char** argv) {
    using Hook = int (*)(CPUState*) noexcept;
    const std::array<Hook, 6> hooks{{srw_sfc_owned_admit, srw_sfc_owned_evasion,
                                   srw_sfc_owned_barrier, srw_sfc_owned_publish,
                                   srw_sfc_owned_commit_enter, finish_hook}};
    CPUState cpu{};
    // Deliberately non-neutral values detect even seemingly harmless resets.
    for (unsigned i = 0; i < 32; ++i) {
        cpu.gpr[i] = 0x12345600u + i;
        cpu.cop0[i] = 0x70001000u + i;
        cpu.gte_data[i] = 0x90002000u + i;
        cpu.gte_ctrl[i] = 0xb0003000u + i;
    }
    cpu.pc = 0x81234560u; cpu.hi = 0x10203040u; cpu.lo = 0xa0b0c0d0u;
    cpu.write_half = psx_write_half;
    for (unsigned i = 0; i < ram.size(); ++i) ram[i] = static_cast<unsigned char>(i * 17u + 9u);
    std::array<unsigned char, sizeof(CPUState)> original_cpu{};
    std::memcpy(original_cpu.data(), &cpu, sizeof(cpu));
    const auto original_ram = ram;
    if (argc == 3 && std::strcmp(argv[1], "invoke") == 0) {
        const auto index = std::strtoul(argv[2], nullptr, 10);
        assert(index < hooks.size());
        // The test driver expects fail-stop 86 before any runtime callback.
        hooks[index](&cpu);
        return 99;
    }
    assert(argc == 1);
    for (auto hook : hooks) {
        assert(hook(&cpu) == 0);
        assert(std::memcmp(&cpu, original_cpu.data(), sizeof(cpu)) == 0);
        assert(ram == original_ram);
        assert(callbacks == 0 && save_blocked == 0 && rewind_blocked == 0);
        assert(hook(nullptr) == 0);
        assert(callbacks == 0);
    }
    std::puts("bridge disabled: 6 hooks preserve entire CPU/RAM; no runtime callbacks");
}
