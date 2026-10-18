#!/usr/bin/env python3
"""Generate a standalone review proposal. Never writes into the source checkout."""
from pathlib import Path
import difflib, json, re, subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent / 'psxrecomp'
REV = '53a057f548cd1f93f1b4d8300caaeded72f4160d'
def source(path):
    return subprocess.check_output(['git','show',f'{REV}:{path}'],cwd=ROOT,text=True)
def once(text, old, new):
    assert text.count(old)==1, (old[:80],text.count(old))
    return text.replace(old,new,1)
header=source('runtime/include/gpu_gl_renderer.h')
clean=re.sub(r'/\*.*?\*/','',header,flags=re.S)
exports=re.findall(r'\b(void|int|uint32_t|uint64_t|float|double)\s+(gl_renderer_\w+)\s*\(([^;]*?)\)\s*;',clean,re.S)
assert len(exports)==157
# Two legacy exports are declared privately by main/debug_server, not the header.
exports += [
 ('int','gl_renderer_get_wide_fast','void'),
 ('int','gl_renderer_vram_diff','uint32_t *count, int bbox[4], int samples[8][2], uint16_t samples_px[8][2]'),
]
# Public mod-facing XR entry points also live in the GL translation unit.
mod_header = re.sub(r'/\*.*?\*/','',source('runtime/include/mod_plugins.h'),flags=re.S)
xr_exports = re.findall(r'\b(void|int)\s+(psx_mod_openxr_\w+)\s*\(([^;]*?)\)\s*;',mod_header,re.S)
assert len(xr_exports)==10
exports += xr_exports
# Every non-const pointer argument is intentionally covered below. Failed image
# reads and zero-record listings leave caller-owned variable-size storage intact.
outputs={
 'hd_texture_cached':['width','height'],
 'vram_diff':['count'],
 'interpolation_source_diag':['source','flip_period','captures','duplicates'],
 'pass_plan':['wanted'],
 'pass_image_textures':['bytes'],
 'interpolation_diag':['enabled','suspended','history_frames','host_hz','target_hz','swaps'],
 'present_probe_take':['skip_delta','swap_delta','dirty_mark_delta','force_remaining'],
 'get_scanlines':['strength'],
 'pgxp_render_stats':['depth_tris','depth_clears','seam_tris'],
 'frame_gen_counts':['generated','real_presents'],
 'frame_gen_costs':['generated','measured','cost_ns'],
 'read_display_hires':['ow','oh'],
 'diag':['gpu_dirty'],
 'perf_prim_split':['out_tex_frac'],
}
structs={'pass_begin_diag','pass_plan_diag','stereo_diag','bloom_debug','scale_info',
         'dynres_stats','host_ledger','render_thread_costs','coh_get','pres_get'}
arrays={'pass_diag':{'out':10},'runtime_diag':{'out':6},
        'pgxp_depth_clear_reasons':{'out':5},'diag':{'pending':5,'pack':5},
        'perf_aggregate':{'out':18},'batch_diag':{'out':9},
        'vram_diff':{'bbox':4,'samples':8,'samples_px':8}}
exceptions={
 'get_swap_interval':'-2',
 'pass_unavailable':'PSX_MOD_RENDER_PASS_BACKEND',
 'local_view_unavailable':'PSX_MOD_RENDER_PASS_BACKEND',
 'stereo_unavailable':'PSX_MOD_RENDER_PASS_BACKEND',
 'perf_ticks':'psx_host_mono_ms()',
 'perf_frequency':'1000u',
 'get_post_gamma':'1.0f',
 'anisotropy':'1',
 'frame_gen_real_share':'1.0',
}
json_values={'frame_gen_json':'"enabled":0,"active":0',
 'render_thread_json':'"active":0',
 'present_thread_json':'"present_thread":{"active":0}'}
lines=['''/* OpenGL-disabled backend. Original portability implementation, not a renderer.
 * All capabilities fail closed. Settings cannot enable an absent backend.
 * Scalar/struct diagnostics are initialized; failed image reads and empty
 * record listings leave caller storage untouched and return zero records.
 * Keep this file's exports synchronized with gpu_gl_renderer.h.
 */
#include "gpu_gl_renderer.h"
#include "gpu_render.h"
#include "host_time.h"
#include "mod_plugins.h"
#include <string.h>

static int stub_json(char *out, size_t cap, const char *fields) {
    size_t n = strlen(fields);
    if (!out || !cap) return 0;
    out[0] = '\\0';
    if (n >= cap) return 0;
    memcpy(out, fields, n + 1);
    return (int)n;
}

/* Private legacy debug ABI, also present when debug tools are compiled out. */
int g_ws_bd_stretch_on, g_ws_bd_stretch_pct, g_ws_bd_phase_thresh, g_ws_bd_phase_mode;
int g_bdg_applied, g_bdg_prims, g_bdg_clearx = -999999;
int g_bdg_cur, g_bdg_base, g_bdg_w, g_bdg_off;
typedef struct { short x0, x1, y0, y1; unsigned char tex; } PrimRec;
PrimRec g_ptrace[200];
int g_ptrace_n;

const GpuRenderBackend *gl_backend_get(void) { return NULL; }
''']
for ret,name,argtext in exports:
    args=' '.join(argtext.split())
    short=name.removeprefix('gl_renderer_')
    names=[]
    for arg in args.split(','):
        arg=arg.strip()
        if arg=='void': continue
        m=re.search(r'(\w+)\s*(?:\[[^\]]*\]\s*)*$',arg)
        assert m,arg
        names.append(m.group(1))
    body=[f'(void){n};' for n in names]
    for out in outputs.get(short,[]): body.append(f'if ({out}) *{out} = 0;')
    if short in structs: body.append('if (out) memset(out, 0, sizeof(*out));')
    for out,n in arrays.get(short,{}).items():
        body.append(f'if ({out}) memset({out}, 0, {n} * sizeof(*{out}));')
    if short=='pass_begin_diag':
        body.append('if (out) { out->reason = "opengl-disabled"; out->resource = "none"; }')
    if name in {'psx_mod_openxr_view','psx_mod_openxr_input','psx_mod_openxr_hands'}:
        out={'psx_mod_openxr_view':'view','psx_mod_openxr_input':'input','psx_mod_openxr_hands':'hands'}[name]
        body.append(f'if ({out} && {out}->struct_size == sizeof(*{out})) {{ memset({out}, 0, sizeof(*{out})); {out}->struct_size = sizeof(*{out});' + (f' {out}->age_ms = UINT32_MAX;' if out=='hands' else '') + ' }')
    if short in json_values:
        value=json.dumps(json_values[short])
        if short=='frame_gen_json': body.append('if (cap <= 0) return 0;')
        body.append(f'return stub_json(out, (size_t)cap, {value});')
    elif ret!='void': body.append(f'return {exceptions.get(short,"0")};')
    lines.append(f'{ret} {name}({args}) {{ '+ ' '.join(body)+' }\n')
stub=''.join(lines)
(HERE/'gpu_gl_renderer_stub.c').write_text(stub)
(HERE/'expected-exports.txt').write_text('gl_backend_get\n'+'\n'.join(n for _,n,_ in exports)+'\n')

cmake=source('runtime/runtime.cmake')
cmake=once(cmake,'include("${PSXRECOMP_ROOT}/runtime/openxr_dependency.cmake")',
'''option(PSX_ENABLE_OPENGL "Build the desktop OpenGL renderer backend" ON)
if(NOT PSX_ENABLE_OPENGL AND PSX_OPENXR)
    message(FATAL_ERROR "PSX_OPENXR requires PSX_ENABLE_OPENGL=ON")
endif()
include("${PSXRECOMP_ROOT}/runtime/openxr_dependency.cmake")''')
cmake=once(cmake,'option(PSX_RECOMP_UI "Build the shared recomp-ui Dear ImGui launcher" ON)',
'''option(PSX_RECOMP_UI "Build the shared recomp-ui Dear ImGui launcher" ON)
if(NOT PSX_ENABLE_OPENGL AND PSX_RECOMP_UI)
    message(FATAL_ERROR
        "The recomp-ui launcher requires desktop OpenGL. "
        "Use -DPSX_RECOMP_UI=OFF with -DPSX_ENABLE_OPENGL=OFF.")
endif()''')
cmake=once(cmake,'set(PSXRECOMP_RUNTIME_SOURCES\n',
'''if(PSX_ENABLE_OPENGL)
    set(_psx_gl_renderer_source "${PSXRECOMP_ROOT}/runtime/src/gpu_gl_renderer.c")
else()
    set(_psx_gl_renderer_source
        "${PSXRECOMP_ROOT}/runtime/src/gpu_gl_renderer_stub.c"
        "${PSXRECOMP_ROOT}/runtime/src/postfx_chain.c")
endif()

set(PSXRECOMP_RUNTIME_SOURCES
''')
cmake=once(cmake,'    ${PSXRECOMP_ROOT}/runtime/src/gpu_gl_renderer.c\n','    ${_psx_gl_renderer_source}\n')
cmake=once(cmake,'set(PSXRECOMP_RUNTIME_SOURCES\n','''# Keep this switch off generated guest shards: only frontend/probe code uses it.
set_property(SOURCE
    "${PSXRECOMP_ROOT}/runtime/src/main.cpp"
    "${PSXRECOMP_ROOT}/runtime/src/quality_probe.c"
    APPEND PROPERTY COMPILE_DEFINITIONS
        "PSX_ENABLE_OPENGL=$<BOOL:${PSX_ENABLE_OPENGL}>")

set(PSXRECOMP_RUNTIME_SOURCES
''')
cmake=once(cmake,'        target_link_libraries(${target} PRIVATE ws2_32 iphlpapi dbghelp comdlg32 opengl32 shell32)',
'''        target_link_libraries(${target} PRIVATE ws2_32 iphlpapi dbghelp comdlg32 shell32)
        if(PSX_ENABLE_OPENGL)
            target_link_libraries(${target} PRIVATE opengl32)
        endif()''')
start=cmake.index('        # GL for gpu_gl_renderer.c.')
end=cmake.index('        # The overlay autocompile watcher',start)
block=cmake[start:end]
cmake=cmake[:start]+'        if(PSX_ENABLE_OPENGL)\n'+''.join('    '+l if l.strip() else l for l in block.splitlines(keepends=True))+'        endif()\n'+cmake[end:]

main=source('runtime/src/main.cpp')
# Reject mods that require GL without mutating presentation state or claiming success.
for sig,reason in [('extern "C" int psx_mod_set_frame_interpolation(\n    uint32_t frames_per_second) {','frame interpolation'),('extern "C" int psx_mod_set_bezel_artwork(const char* path) {','bezel artwork')]:
    main=once(main,sig,sig+f'''
#if defined(PSX_ENABLE_OPENGL) && !PSX_ENABLE_OPENGL
    std::fprintf(stderr, "psxrecomp: {reason} requires an OpenGL-enabled build\\n");
    return 0;
#endif''')
# Quality probes must not create temporary OpenGL windows on software-only hosts.
sig='static int quality_gl_probe(char* out, size_t cap) {'
main=once(main,sig,sig+'''
#if defined(PSX_ENABLE_OPENGL) && !PSX_ENABLE_OPENGL
    if (out && cap) out[0] = 0;
    return 0;
#endif''')
# Keep explicit hidden-GL validation honest. Never turn it into a fake SW pass.
main=once(main,'    if (g_headless_opengl) g_video_renderer = 1;',
'''#if defined(PSX_ENABLE_OPENGL) && !PSX_ENABLE_OPENGL
    if (g_headless_opengl) {
        std::fprintf(stderr, "psxrecomp: --headless-opengl requires an OpenGL-enabled build\\n");
        return 1;
    }
#endif
    if (g_headless_opengl) g_video_renderer = 1;''')
net='''    if (net_cfg.enabled && !psx_mod_netplay_renderer_allowed(g_video_renderer)) {
        std::fprintf(stderr, "psxrecomp: this title's netplay profile requires OpenGL "
                             "retained textures; select the OpenGL renderer\\n");
        return 1;
    }
'''
main=once(main,net,'')
old='''        std::fprintf(stdout, "psxrecomp: Vulkan renderer is not available in this build "
                             "(PSX_ENABLE_VULKAN=OFF); using OpenGL instead.\\n");
        g_video_renderer = 1;'''
new='''#if defined(PSX_ENABLE_OPENGL) && !PSX_ENABLE_OPENGL
        std::fprintf(stdout, "psxrecomp: Vulkan renderer is unavailable; using software instead.\\n");
        g_video_renderer = 0;
#else
        std::fprintf(stdout, "psxrecomp: Vulkan renderer is not available in this build "
                             "(PSX_ENABLE_VULKAN=OFF); using OpenGL instead.\\n");
        g_video_renderer = 1;
#endif'''
main=once(main,old,new)
marker='''    /* Netplay: CPU VRAM is digest/snap authority. Prefer dual-raster OpenGL'''
main=once(main,marker,'''#if defined(PSX_ENABLE_OPENGL) && !PSX_ENABLE_OPENGL
    if (g_video_renderer == 1) {
        std::fprintf(stdout, "psxrecomp: OpenGL renderer is disabled in this build; using software instead.\\n");
        g_video_renderer = 0;
    }
    g_frame_interpolation = 0;
#endif
'''+net+marker)
main=once(main,'''#ifdef _WIN32
    SDL_SetHint(SDL_HINT_RENDER_DRIVER, "opengl");
#endif''','''#if defined(_WIN32) && (!defined(PSX_ENABLE_OPENGL) || PSX_ENABLE_OPENGL)
    SDL_SetHint(SDL_HINT_RENDER_DRIVER, "opengl");
#endif''')
main=once(main,'''    if (!sdl_renderer)
        sdl_renderer = SDL_CreateRenderer(sdl_window, -1, SDL_RENDERER_ACCELERATED);
    if (!sdl_renderer) {''','''    if (!sdl_renderer)
        sdl_renderer = SDL_CreateRenderer(sdl_window, -1, SDL_RENDERER_ACCELERATED);
    if (!sdl_renderer)
        sdl_renderer = SDL_CreateRenderer(sdl_window, -1, SDL_RENDERER_SOFTWARE);
    if (!sdl_renderer) {''')

probe=source('runtime/src/quality_probe.c')
probe=once(probe,'    if (!SDL_WasInit(SDL_INIT_VIDEO)) return 0;',
'''#if defined(PSX_ENABLE_OPENGL) && !PSX_ENABLE_OPENGL
    return 0;
#else
    if (!SDL_WasInit(SDL_INIT_VIDEO)) return 0;''')
probe=once(probe,'    return ok;\n}', '    return ok;\n#endif\n}')
patch=[]
for path,new in [('runtime/runtime.cmake',cmake),('runtime/src/main.cpp',main),('runtime/src/quality_probe.c',probe)]:
    patch.extend(difflib.unified_diff(source(path).splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/'+path,tofile='b/'+path))
patch.extend(difflib.unified_diff([],stub.splitlines(keepends=True),fromfile='/dev/null',tofile='b/runtime/src/gpu_gl_renderer_stub.c'))
(HERE/'software-only.patch').write_text(''.join(patch))

# Compile/link this test together with the stub, with runtime/include on -I.
# Its mock monotonic clock makes clock contracts deterministic; no SDL or GL.
test=['''/* Standalone contract test; no BIOS, game code, SDL, display, or GL needed. */
#include "gpu_gl_renderer.h"
#include "gpu_render.h"
#include "mod_plugins.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern const GpuRenderBackend *gl_backend_get(void);
extern int gl_renderer_get_wide_fast(void);
extern int gl_renderer_vram_diff(uint32_t *count, int bbox[4], int samples[8][2], uint16_t samples_px[8][2]);
static uint64_t fake_now = 1234;
uint64_t psx_host_mono_ms(void) { return fake_now; }
''']
for ret,name,args in exports:
    test.append(f'static {ret} (*volatile require_{name})({" ".join(args.split())}) = {name};\n')
test.append('''static void require_zero(const void *p, size_t n) {
    const unsigned char *b = p;
    for (size_t i = 0; i < n; ++i) assert(b[i] == 0);
}
int main(void) {
''')
for _,name,_ in exports: test.append(f'    assert(require_{name} != NULL);\n')
test.append('''    assert(gl_backend_get() == NULL);
    assert(!gl_renderer_get_wide_fast());
    PSXModOpenXRInput input; memset(&input,0xA5,sizeof input); input.struct_size=sizeof input;
    assert(!psx_mod_openxr_input(&input)); assert(input.struct_size==sizeof input);
    input.struct_size=0; require_zero(&input,sizeof input);
    PSXModOpenXRHands hands; memset(&hands,0xA5,sizeof hands); hands.struct_size=sizeof hands;
    assert(!psx_mod_openxr_hands(&hands)); assert(hands.struct_size==sizeof hands && hands.age_ms==UINT32_MAX);
    hands.struct_size=0; hands.age_ms=0; require_zero(&hands,sizeof hands);
    PSXModRenderView view; memset(&view,0xA5,sizeof view); view.struct_size=sizeof view;
    assert(!psx_mod_openxr_view(0,&view)); assert(view.struct_size==sizeof view);
    view.struct_size=0; require_zero(&view,sizeof view);
    assert(!psx_mod_openxr_enable(1)); assert(!psx_mod_openxr_begin(320,240,1));
    assert(!psx_mod_openxr_end(0)); psx_mod_openxr_recenter();
    uint32_t mismatch_count=99; int bbox[4], samples[8][2]; uint16_t samples_px[8][2];
    memset(bbox,0xA5,sizeof bbox); memset(samples,0xA5,sizeof samples); memset(samples_px,0xA5,sizeof samples_px);
    assert(!gl_renderer_vram_diff(&mismatch_count,bbox,samples,samples_px));
    assert(!mismatch_count); require_zero(bbox,sizeof bbox);
    require_zero(samples,sizeof samples); require_zero(samples_px,sizeof samples_px);
    assert(!gl_renderer_init_context(NULL));
    assert(!gl_renderer_texture_banks_supported());
    assert(!gl_renderer_projective_supported());
    assert(!gl_renderer_render_thread_start(2));
    assert(!gl_renderer_render_thread_active());
    assert(!gl_renderer_present_thread_active());
    assert(gl_renderer_get_swap_interval() == -2);
    assert(gl_renderer_pass_unavailable() == PSX_MOD_RENDER_PASS_BACKEND);
    assert(gl_renderer_local_view_unavailable() == PSX_MOD_RENDER_PASS_BACKEND);
    assert(gl_renderer_stereo_unavailable() == PSX_MOD_RENDER_PASS_BACKEND);
    assert(!gl_renderer_pass_ready());
    assert(!gl_renderer_pass_begin(0,0,320,240,1,2,0));
    assert(!gl_renderer_local_view_begin(0,0,320,240));
    assert(!gl_renderer_stereo_begin(0,0,320,240,0));
    uint32_t wanted = 99, alpha[2] = {42,43};
    assert(!gl_renderer_pass_plan(2,0,alpha,2,&wanted));
    assert(wanted == 0 && alpha[0] == 42 && alpha[1] == 43);
    GLRenderPassBeginDiag begin;
    memset(&begin, 0xA5, sizeof begin);
    gl_renderer_pass_begin_diag(&begin);
    assert(!strcmp(begin.reason,"opengl-disabled"));
    assert(!strcmp(begin.resource,"none"));
    begin.reason = NULL; begin.resource = NULL;
    require_zero(&begin, sizeof begin);
    GlScaleInfo scale; memset(&scale,0xA5,sizeof scale);
    assert(!gl_renderer_scale_info(&scale)); require_zero(&scale,sizeof scale);
    GlDynresStats dyn; memset(&dyn,0xA5,sizeof dyn);
    gl_renderer_dynres_stats(&dyn); require_zero(&dyn,sizeof dyn);
    GlHostLedger ledger; memset(&ledger,0xA5,sizeof ledger);
    gl_renderer_host_ledger(&ledger); require_zero(&ledger,sizeof ledger);
    GlRthCosts costs; memset(&costs,0xA5,sizeof costs);
    gl_renderer_render_thread_costs(&costs); require_zero(&costs,sizeof costs);
    uint64_t a=1,b=2,c=3; int d=4;
    gl_renderer_present_probe_take(&a,&b,&c,&d);
    assert(!a && !b && !c && !d);
    a=b=c=1; gl_renderer_frame_gen_costs(&a,&b,&c);
    assert(!a && !b && !c);
    uint32_t w=1,h=1;
    assert(!gl_renderer_hd_texture_cached(1,1,&w,&h)); assert(!w && !h);
    double perf[18]; memset(perf,0xA5,sizeof perf);
    assert(!gl_renderer_perf_aggregate(-1,perf)); require_zero(perf,sizeof perf);
    uint64_t pass[10]; memset(pass,0xA5,sizeof pass);
    gl_renderer_pass_diag(pass); require_zero(pass,sizeof pass);
    uint64_t batch[9]; memset(batch,0xA5,sizeof batch);
    gl_renderer_batch_diag(batch); require_zero(batch,sizeof batch);
    int pending[5], pack[5]; memset(pending,0xA5,sizeof pending); memset(pack,0xA5,sizeof pack);
    d=1; gl_renderer_diag(&d,pending,pack); assert(!d);
    require_zero(pending,sizeof pending); require_zero(pack,sizeof pack);
    float strength=1; assert(!gl_renderer_get_scanlines(&strength)); assert(strength==0);
    assert(gl_renderer_get_post_gamma()==1.0f);
    assert(gl_renderer_frame_gen_real_share()==1.0);
    assert(gl_renderer_anisotropy()==1);
    int num=16,den=9; assert(!gl_renderer_fit_wide_aspect(320,&num,&den));
    assert(num==16 && den==9);
    uint32_t pixel=0xfeed1234; int ow=1,oh=1;
    assert(!gl_renderer_read_display_hires(0,0,1,1,&pixel,1,&ow,&oh));
    assert(!ow && !oh && pixel==0xfeed1234);
    assert(gl_renderer_perf_ticks()==1234);
    fake_now=2345; assert(gl_renderer_perf_ticks()==2345);
    assert(gl_renderer_perf_frequency()==1000);
    char out[128];
    assert(gl_renderer_render_thread_json(out,sizeof out)>0);
    assert(!strcmp(out,"\\\"active\\\":0"));
    assert(gl_renderer_frame_gen_json(out,sizeof out)>0);
    assert(!strcmp(out,"\\\"enabled\\\":0,\\\"active\\\":0"));
    assert(gl_renderer_present_thread_json(out,sizeof out)>0);
    assert(!strcmp(out,"\\\"present_thread\\\":{\\\"active\\\":0}"));
    out[0]='x'; assert(!gl_renderer_frame_gen_json(out,1)); assert(!out[0]);
    out[0]='x'; assert(!gl_renderer_frame_gen_json(out,-1)); assert(out[0]=='x');
    assert(!gl_renderer_frame_gen_json(NULL,100));
    assert(!gl_renderer_render_thread_json(NULL,0));
    gl_renderer_pass_begin_diag(NULL); gl_renderer_diag(NULL,NULL,NULL);
    gl_renderer_interpolation_diag(NULL,NULL,NULL,NULL,NULL,NULL);
    gl_renderer_pgxp_render_stats(NULL,NULL,NULL);
    gl_renderer_shutdown();
    puts("PASS: all 170 GL/XR function exports linked; disabled-backend contracts verified");
    return 0;
}
''')
(HERE/'test_gl_stub_contract.c').write_text(''.join(test))
print(f'Created proposal with {len(exports)+1} exports in {HERE}')
