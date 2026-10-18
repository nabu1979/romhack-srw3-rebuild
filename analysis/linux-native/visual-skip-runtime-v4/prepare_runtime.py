#!/usr/bin/env python3
"""Materialize one hash-pinned private runtime copy; never patch the input."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
PINS = {
    'runtime/src/debug_server.c': '82ce243cc480aabca8a268e2973b98a4fbea06a3e487e400e9ba6ea49aa1809f',
    'runtime/include/debug_server.h': 'c0a03161df5e0c332f9f4133123a5c029b650e52ee564021e34f0a7f7b8ad213',
    'runtime/src/main.cpp': 'd6ef6ccfae9635ab78e6a94486d9f1b04822ad469e41f31af05ff4e7386f45d5',
    'runtime/runtime.cmake': '461a98aeca86eefdc9a913700040f6d31f0d59eb8dedd2050eb4d00f4de359a2',
    'runtime/src/recomp_audio_drc.h': '1f947669341eafab39f6a5a654924f0fdf98d67a73858947173262080eac95b2',
    'runtime/src/psx_sdl_audio.cpp': 'cbe09011c2db52cf0a421616b21422793b3456eab1a2497e9176a665a42e0814',
}
COORDINATOR_PINS = {
    'visual_skip_scope.h': 'bc39f6bc16ff3d216e1959397acb363a1f57b870b04497d477e6308e6b5fc2d4',
    'visual_skip_scope.cpp': '7106b482f5927d9efe04fcd66f800e2524b2df574d3c5b8a3daedd907d2f2b0f',
}
def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)
def once(text: str, old: str, new: str) -> str:
    require(text.count(old) == 1, f'expected one anchor: {old[:100]!r}')
    return text.replace(old, new, 1)
def patch_main(source: str) -> str:
    text = source
    includes = '''#include <atomic>
#include "srw_visual_skip_host.h"
#include "host_output_scope.h"
#include "drc_output_reset.h"
#include "psx_openxr.h"
static bool srw_visual_skip_audio_quiet(void);
static void srw_visual_skip_cancel_host(bool new_timeline);
static void srw_visual_skip_note_event(const SDL_Event& event);
static void srw_visual_skip_check_title_health(void);
'''
    text = once(text, '#include <atomic>\n', includes)
    for signature in [
        'static void host_pause_loop(void) {',
        'static void rewind_host_pause_loop(void) {',
        'static void savestate_menu_host_pause_loop(void) {',
        'extern "C" unsigned psx_video_apply_live(const PsxHostVideoSettings *next) {',
    ]:
        text = once(text, signature, signature+'\n    srw_visual_skip_cancel_host(false);')
    for signature in [
        'static void present_session_reset(void) {',
        'static void shutdown_runtime(void) {',
        'static void teardown_game_session_keep_lobby(void) {',
        'extern "C" void psx_frontend_on_savestate_loaded(void) {',
        'extern "C" void psx_frontend_on_rb_snap_loaded(void) {',
    ]:
        text = once(text, signature, signature+'\n    srw_visual_skip_cancel_host(true);')
    text = once(text, '    return s_presentation_fast_forward;\n',
                '    return s_presentation_fast_forward || srw_visual_skip_host_active();\n')
    text = once(text, 'static void sdl_drc_callback(void* /*user*/, Uint8* stream, int len) {\n',
        'static void sdl_drc_callback(void* /*user*/, Uint8* stream, int len) {\n'
        '    if (srw_visual_skip_audio_quiet()) { std::memset(stream, 0, (size_t)len); return; }\n')
    text = once(text, 'static void sdl_audio_pump(bool discard_output = false) {\n',
        'static void sdl_audio_pump(bool discard_output = false) {\n'
        '    discard_output = discard_output || srw_visual_skip_host_active();\n')
    text = once(text,
        '    return psx_netplay_is_resimulating() || psx_selfcheck_resim_active() ||\n'
        '           s_audio_gate == AUDIO_GATE_MUTED;\n',
        '    return psx_netplay_is_resimulating() || psx_selfcheck_resim_active() ||\n'
        '           s_audio_gate == AUDIO_GATE_MUTED || srw_visual_skip_host_active();\n')
    text = once(text, 'static void sdl_audio_pump_midframe(void) {\n',
        'static void sdl_audio_pump_midframe(void) {\n'
        '    srw_visual_skip_check_title_health();\n'
        '    if (srw_visual_skip_host_active()) { sdl_audio_pump(true); return; }\n')
    text = once(text, 'static void sdl_audio_update(int hard_mute_active, int turbo_sink_active) {\n',
        'static void sdl_audio_update(int hard_mute_active, int turbo_sink_active) {\n'
        '    if (srw_visual_skip_host_active()) { sdl_audio_pump(true); return; }\n')
    text = once(text, 'static bool drain_host_events() {\n    SDL_Event ev;\n    while (SDL_PollEvent(&ev)) {\n',
        'static bool drain_host_events() {\n    SDL_Event ev;\n    while (SDL_PollEvent(&ev)) {\n'
        '        srw_visual_skip_note_event(ev);\n')
    text = once(text, 'static NetplayVblankEpilogue sdl_vblank_present_body(void) {\n',
        '#include "srw_visual_skip_runtime_host.inc"\n\n'
        'static NetplayVblankEpilogue sdl_vblank_present_body(void) {\n')
    text = once(text, '#ifndef PSX_SDL_NO_AUDIO\n    /* Optional turbo host sink advances',
        '    srw_visual_skip_check_capability();\n\n'
        '#ifndef PSX_SDL_NO_AUDIO\n    /* Optional turbo host sink advances')
    text = once(text, '    if (g_headless) {\n#ifndef PSX_NO_DEBUG_TOOLS\n        headless_present_image_ring_capture();',
        '    srw_visual_skip_check_capability();\n'
        '    if (srw_visual_skip_host_active()) {\n'
        '        srw_visual_skip_present_held_if_needed();\n'
        '        ep.skip_pace = 1;\n'
        '        return ep;\n'
        '    }\n\n'
        '    if (g_headless) {\n#ifndef PSX_NO_DEBUG_TOOLS\n        headless_present_image_ring_capture();')
    return text

def prepare(source_root: Path) -> dict[str, bytes]:
    source_root = source_root.resolve()
    raw = {}
    for name, digest in PINS.items():
        data = (source_root/name).read_bytes()
        require(sha(data) == digest, f'unapproved source identity: {name}')
        raw[name] = data
    coordinator = HERE.parent/'visual-skip-scope'
    for name, digest in COORDINATOR_PINS.items():
        require(sha((coordinator/name).read_bytes()) == digest, f'unapproved coordinator identity: {name}')
    output = {
        'runtime/src/debug_server.c': once(raw['runtime/src/debug_server.c'].decode(),
            'int debug_server_get_input_override(void)\n{',
            (HERE/'debug_input_pending.inc').read_text() + 'int debug_server_get_input_override(void)\n{').encode(),
        'runtime/include/debug_server.h': once(raw['runtime/include/debug_server.h'].decode(),
            'int debug_server_get_input_override(void);',
            'int debug_server_input_override_pending(void); /* Non-consuming, includes scheduled routes. */\n'
            'int debug_server_get_input_override(void);').encode(),
        'runtime/src/main.cpp': patch_main(raw['runtime/src/main.cpp'].decode()).encode(),
        'runtime/runtime.cmake': once(raw['runtime/runtime.cmake'].decode(),
            'set(PSXRECOMP_RUNTIME_SOURCES\n    ${PSXRECOMP_ROOT}/runtime/src/main.cpp\n',
            'set(PSXRECOMP_RUNTIME_SOURCES\n    ${PSXRECOMP_ROOT}/runtime/src/main.cpp\n'
            '    ${PSXRECOMP_ROOT}/runtime/src/srw_visual_skip_scope.cpp\n').encode(),
        'runtime/src/srw_visual_skip_scope.cpp': (coordinator/'visual_skip_scope.cpp').read_bytes(),
        'runtime/include/visual_skip_scope.h': (coordinator/'visual_skip_scope.h').read_bytes(),
        'runtime/include/host_output_scope.h': (HERE/'host_output_scope.h').read_bytes(),
        'runtime/include/drc_output_reset.h': (HERE/'drc_output_reset.h').read_bytes(),
        'runtime/include/srw_visual_skip_host.h': (HERE/'srw_visual_skip_host.h').read_bytes(),
        'runtime/src/srw_visual_skip_runtime_host.inc': (HERE/'runtime_host.inc').read_bytes(),
    }
    return output

def materialize(source_root: Path, output_root: Path, overlay_only: bool=False) -> dict:
    source_root = source_root.resolve()
    output_root = output_root.resolve()
    require(source_root != output_root and source_root not in output_root.parents,
            'output must be separate from and outside the original source tree')
    require(output_root not in source_root.parents, 'output cannot contain input tree')
    require(not output_root.exists(), 'output must not exist; no in-place or repeated patching')
    outputs = prepare(source_root) # All identity/anchor checks BEFORE output creation.
    if overlay_only:
        output_root.mkdir(parents=True)
    else:
        shutil.copytree(source_root, output_root,
            ignore=shutil.ignore_patterns('.git', 'build', '.build', '__pycache__'))
    for name, data in outputs.items():
        dest=output_root/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    for name,digest in PINS.items():
        require(sha((source_root/name).read_bytes())==digest, f'input changed during preparation: {name}')
    manifest={'schema':'srw3-private-visual-skip-runtime-v4',
              'scope':'software_sdl2_host_output_only_guest_unconnected',
              'full_copy':not overlay_only,'input_pins':PINS,
              'outputs':{name:sha(data) for name,data in outputs.items()}}
    (output_root/'visual-skip-runtime-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root',type=Path,required=True)
    p.add_argument('--output-root',type=Path,required=True)
    p.add_argument('--overlay-only',action='store_true',help='write changed files only; not a build tree')
    a=p.parse_args()
    print(json.dumps(materialize(a.source_root,a.output_root,a.overlay_only),indent=2))
if __name__=='__main__': main()
