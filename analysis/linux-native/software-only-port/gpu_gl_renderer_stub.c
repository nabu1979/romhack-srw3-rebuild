/* OpenGL-disabled backend. Original portability implementation, not a renderer.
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
    out[0] = '\0';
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
int gl_renderer_init_context(struct SDL_Window *win) { (void)win; return 0; }
int gl_renderer_select_texture_bank(uint16_t id) { (void)id; return 0; }
int gl_renderer_select_texture_bank_live_clut(uint16_t id) { (void)id; return 0; }
int gl_renderer_texture_banks_supported(void) { return 0; }
void gl_renderer_set_hd_texture_mode(int enabled) { (void)enabled; }
void gl_renderer_clear_hd_texture_cache(void) {  }
int gl_renderer_hd_texture_cached(uint64_t key, uint64_t generation, uint32_t* width, uint32_t* height) { (void)key; (void)generation; (void)width; (void)height; if (width) *width = 0; if (height) *height = 0; return 0; }
void gl_renderer_set_swap_interval(int interval) { (void)interval; }
int gl_renderer_get_swap_interval(void) { return -2; }
void gl_renderer_set_interpolation(int enabled, double host_hz, double target_hz, double source_hz, int blend_mode) { (void)enabled; (void)host_hz; (void)target_hz; (void)source_hz; (void)blend_mode; }
void gl_renderer_set_interpolation_suspended(int suspended) { (void)suspended; }
void gl_renderer_set_interpolation_blend(int blend_mode) { (void)blend_mode; }
void gl_renderer_set_interpolation_source(int source) { (void)source; }
void gl_renderer_interpolation_source_diag(int *source, uint32_t *flip_period, uint64_t *captures, uint64_t *duplicates) { (void)source; (void)flip_period; (void)captures; (void)duplicates; if (source) *source = 0; if (flip_period) *flip_period = 0; if (captures) *captures = 0; if (duplicates) *duplicates = 0; }
int gl_renderer_pass_ready(void) { return 0; }
uint32_t gl_renderer_pass_unavailable(void) { return PSX_MOD_RENDER_PASS_BACKEND; }
void gl_renderer_pass_force_refuse(int on) { (void)on; }
uint32_t gl_renderer_pass_plan(uint32_t period_vblanks, uint32_t shown_after_vblanks, uint32_t *alpha_q16, uint32_t max, uint32_t *wanted) { (void)period_vblanks; (void)shown_after_vblanks; (void)alpha_q16; (void)max; (void)wanted; if (wanted) *wanted = 0; return 0; }
int gl_renderer_pass_begin(int x, int y, int w, int h, int open_gen, uint32_t period_vblanks, int reuse_backup) { (void)x; (void)y; (void)w; (void)h; (void)open_gen; (void)period_vblanks; (void)reuse_backup; return 0; }
void gl_renderer_pass_begin_diag(GLRenderPassBeginDiag *out) { (void)out; if (out) memset(out, 0, sizeof(*out)); if (out) { out->reason = "opengl-disabled"; out->resource = "none"; } }
void gl_renderer_pass_set_flip_shown(int shown) { (void)shown; }
void gl_renderer_pass_end(uint32_t alpha_q16, int keep) { (void)alpha_q16; (void)keep; }
uint32_t gl_renderer_pass_leaks(void) { return 0; }
int gl_renderer_pass_verify_vram(void) { return 0; }
void gl_renderer_pass_note_cost(uint64_t ticks) { (void)ticks; }
void gl_renderer_pass_service_presents(void) {  }
void gl_renderer_pass_diag(uint64_t out[10]) { (void)out; if (out) memset(out, 0, 10 * sizeof(*out)); }
void gl_renderer_pass_plan_diag(GLRenderPassPlanDiag *out) { (void)out; if (out) memset(out, 0, sizeof(*out)); }
uint64_t gl_renderer_pass_journaled(void) { return 0; }
uint64_t gl_renderer_pass_backups_reused(void) { return 0; }
uint32_t gl_renderer_pass_image_textures(uint64_t *bytes) { (void)bytes; if (bytes) *bytes = 0; return 0; }
void gl_renderer_pass_dump_arm(const char *dir, int generations) { (void)dir; (void)generations; }
uint32_t gl_renderer_local_view_unavailable(void) { return PSX_MOD_RENDER_PASS_BACKEND; }
int gl_renderer_local_view_begin(int x, int y, int w, int h) { (void)x; (void)y; (void)w; (void)h; return 0; }
int gl_renderer_local_view_end(int keep) { (void)keep; return 0; }
uint32_t gl_renderer_stereo_unavailable(void) { return PSX_MOD_RENDER_PASS_BACKEND; }
int gl_renderer_stereo_begin(int x, int y, int w, int h, int reuse_backup) { (void)x; (void)y; (void)w; (void)h; (void)reuse_backup; return 0; }
int gl_renderer_stereo_end(uint32_t eye, int keep) { (void)eye; (void)keep; return 0; }
void gl_renderer_stereo_stage_reset(void) {  }
int gl_renderer_stereo_stage_readback(uint32_t eye,uint32_t width,uint32_t height,uint8_t *rgba) { (void)eye; (void)width; (void)height; (void)rgba; return 0; }
int gl_renderer_stereo_publish(uint64_t pair_id, uint64_t guest_cycle, const int32_t eye_view[2][3]) { (void)pair_id; (void)guest_cycle; (void)eye_view; return 0; }
void gl_renderer_stereo_reset(void) {  }
int gl_renderer_stereo_set_presentation(uint32_t mode) { (void)mode; return 0; }
void gl_renderer_stereo_dump_arm(const char *dir, int pairs) { (void)dir; (void)pairs; }
uint32_t gl_renderer_stereo_capture_records(GLRenderStereoCapture *out, uint32_t capacity) { (void)out; (void)capacity; return 0; }
void gl_renderer_stereo_diag(GLRenderStereoDiag *out) { (void)out; if (out) memset(out, 0, sizeof(*out)); }
uint64_t gl_renderer_perf_ticks(void) { return psx_host_mono_ms(); }
uint64_t gl_renderer_perf_frequency(void) { return 1000u; }
int gl_renderer_interpolation_owns_cadence(void) { return 0; }
void gl_renderer_interpolation_diag(int *enabled, int *suspended, int *history_frames, double *host_hz, double *target_hz, uint64_t *swaps) { (void)enabled; (void)suspended; (void)history_frames; (void)host_hz; (void)target_hz; (void)swaps; if (enabled) *enabled = 0; if (suspended) *suspended = 0; if (history_frames) *history_frames = 0; if (host_hz) *host_hz = 0; if (target_hz) *target_hz = 0; if (swaps) *swaps = 0; }
void gl_renderer_runtime_diag(uint64_t out[6]) { (void)out; if (out) memset(out, 0, 6 * sizeof(*out)); }
void gl_renderer_present(const uint32_t *pixels, int src_w, int src_h, int linear, int force_4_3, int content_w) { (void)pixels; (void)src_w; (void)src_h; (void)linear; (void)force_4_3; (void)content_w; }
int gl_renderer_set_bezel(const void *rgba, int w, int h) { (void)rgba; (void)w; (void)h; return 0; }
int gl_renderer_has_bezel(void) { return 0; }
void gl_renderer_set_bloom(float strength) { (void)strength; }
float gl_renderer_get_bloom(void) { return 0; }
void gl_renderer_set_post_shader(const char *path) { (void)path; }
int gl_renderer_post_shader_loaded(void) { return 0; }
void gl_renderer_bloom_debug(float strength, float threshold, int time, GlBloomInfo *out) { (void)strength; (void)threshold; (void)time; (void)out; if (out) memset(out, 0, sizeof(*out)); }
int gl_renderer_set_post_aa(int mode) { (void)mode; return 0; }
int gl_renderer_post_aa(void) { return 0; }
uint64_t gl_renderer_post_aa_passes(void) { return 0; }
double gl_renderer_post_aa_gpu_us(void) { return 0; }
void gl_renderer_present_blank(void) {  }
int gl_renderer_present_hold_last(void) { return 0; }
void gl_renderer_sync_cpu(void) {  }
void gl_renderer_flush_cpu_uploads(void) {  }
void gl_renderer_invalidate_present(void) {  }
void gl_renderer_restage_vram_after_savestate(void) {  }
void gl_renderer_set_cpu_auth_dual(int on) { (void)on; }
void gl_renderer_set_fmv_filter(int cfg_value) { (void)cfg_value; }
void gl_renderer_set_fmv_chroma_smoothing(int on) { (void)on; }
int gl_renderer_fmv_chroma_smoothing(void) { return 0; }
uint64_t gl_renderer_fmv_chroma_frames(void) { return 0; }
void gl_renderer_note_present_depth24(int d24) { (void)d24; }
int gl_renderer_cpu_auth_dual(void) { return 0; }
void gl_renderer_present_probe_reset(void) {  }
void gl_renderer_present_probe_take(uint64_t *skip_delta, uint64_t *swap_delta, uint64_t *dirty_mark_delta, int *force_remaining) { (void)skip_delta; (void)swap_delta; (void)dirty_mark_delta; (void)force_remaining; if (skip_delta) *skip_delta = 0; if (swap_delta) *swap_delta = 0; if (dirty_mark_delta) *dirty_mark_delta = 0; if (force_remaining) *force_remaining = 0; }
int gl_renderer_present_rect_dirty(int disp_x, int disp_y, int w, int h) { (void)disp_x; (void)disp_y; (void)w; (void)h; return 0; }
void gl_renderer_present_vram(int disp_x, int disp_y, int w, int h, int linear, int force_4_3) { (void)disp_x; (void)disp_y; (void)w; (void)h; (void)linear; (void)force_4_3; }
int gl_renderer_present_wide_fbo(int disp_x, int disp_y, int disp_h, int linear) { (void)disp_x; (void)disp_y; (void)disp_h; (void)linear; return 0; }
void gl_renderer_set_display_aspect(int num, int den) { (void)num; (void)den; }
void gl_renderer_set_scanlines(int on, float strength) { (void)on; (void)strength; }
int gl_renderer_get_scanlines(float *strength) { (void)strength; if (strength) *strength = 0; return 0; }
void gl_renderer_set_post_gamma(float gamma) { (void)gamma; }
float gl_renderer_get_post_gamma(void) { return 1.0f; }
void gl_renderer_set_wide_fast(int on) { (void)on; }
int gl_renderer_pgxp_render_wanted(void) { return 0; }
void gl_renderer_set_pgxp_depth(int on) { (void)on; }
void gl_renderer_set_texture_lod(int mode, int aniso) { (void)mode; (void)aniso; }
int gl_renderer_texture_lod(void) { return 0; }
int gl_renderer_anisotropy(void) { return 1; }
void gl_renderer_set_accurate_blending(int on) { (void)on; }
int gl_renderer_accurate_blending(void) { return 0; }
void gl_renderer_set_dithering(int mode) { (void)mode; }
int gl_renderer_dithering(void) { return 0; }
int gl_renderer_get_pgxp_depth(void) { return 0; }
void gl_renderer_set_pgxp_color_perspective(int on) { (void)on; }
int gl_renderer_get_pgxp_color_perspective(void) { return 0; }
void gl_renderer_set_pgxp_seam(int mode) { (void)mode; }
int gl_renderer_get_pgxp_seam(void) { return 0; }
void gl_renderer_set_pgxp_depth_threshold(float sz) { (void)sz; }
void gl_renderer_pgxp_depth_clear_reasons(uint64_t out[5]) { (void)out; if (out) memset(out, 0, 5 * sizeof(*out)); }
void gl_renderer_pgxp_render_stats(uint64_t *depth_tris, uint64_t *depth_clears, uint64_t *seam_tris) { (void)depth_tris; (void)depth_clears; (void)seam_tris; if (depth_tris) *depth_tris = 0; if (depth_clears) *depth_clears = 0; if (seam_tris) *seam_tris = 0; }
int gl_renderer_scale_info(GlScaleInfo *out) { (void)out; if (out) memset(out, 0, sizeof(*out)); return 0; }
void gl_renderer_set_dynamic_resolution(int on) { (void)on; }
int gl_renderer_dynamic_resolution_ceiling(void) { return 0; }
int gl_renderer_request_internal_scale(int scale) { (void)scale; return 0; }
int gl_renderer_step_internal_scale_now(int scale) { (void)scale; return 0; }
void gl_renderer_dynres_stats(GlDynresStats *out) { (void)out; if (out) memset(out, 0, sizeof(*out)); }
void gl_renderer_set_frame_generation(int on) { (void)on; }
void gl_renderer_fg_source(const uint32_t id[3], const int32_t pc[9], const int32_t h[3], const int32_t x[3], const int32_t y[3]) { (void)id; (void)pc; (void)h; (void)x; (void)y; }
int gl_renderer_frame_generation(void) { return 0; }
void gl_renderer_frame_gen_configure(double refresh_hz, double guest_hz) { (void)refresh_hz; (void)guest_hz; }
double gl_renderer_frame_gen_real_share(void) { return 1.0; }
void gl_renderer_set_frame_generation_method(int method) { (void)method; }
int gl_renderer_frame_generation_method(void) { return 0; }
void gl_renderer_frame_gen_hold(GlFgHold kind, double secs) { (void)kind; (void)secs; }
int gl_renderer_frame_gen_json(char *out, int cap) { (void)out; (void)cap; if (cap <= 0) return 0; return stub_json(out, (size_t)cap, "\"enabled\":0,\"active\":0"); }
void gl_renderer_frame_gen_counts(uint64_t *generated, uint64_t *real_presents) { (void)generated; (void)real_presents; if (generated) *generated = 0; if (real_presents) *real_presents = 0; }
void gl_renderer_frame_gen_costs(uint64_t *generated, uint64_t *measured, uint64_t *cost_ns) { (void)generated; (void)measured; (void)cost_ns; if (generated) *generated = 0; if (measured) *measured = 0; if (cost_ns) *cost_ns = 0; }
void gl_renderer_host_ledger(GlHostLedger *out) { (void)out; if (out) memset(out, 0, sizeof(*out)); }
void gl_renderer_render_thread_measure(int on) { (void)on; }
void gl_renderer_render_thread_costs(GlRthCosts *out) { (void)out; if (out) memset(out, 0, sizeof(*out)); }
int gl_renderer_fit_wide_aspect(int disp_w, int *num, int *den) { (void)disp_w; (void)num; (void)den; return 0; }
int gl_renderer_read_display_hires(int x, int y, int w, int h, uint32_t *out, int cap_px, int *ow, int *oh) { (void)x; (void)y; (void)w; (void)h; (void)out; (void)cap_px; (void)ow; (void)oh; if (ow) *ow = 0; if (oh) *oh = 0; return 0; }
int gl_renderer_capture_display_hires(uint32_t *out, int pitch_bytes, int x, int y, int w, int h) { (void)out; (void)pitch_bytes; (void)x; (void)y; (void)w; (void)h; return 0; }
void gl_renderer_shutdown(void) {  }
int gl_renderer_fbo_peek(int x, int y, int w, int h, uint16_t *out) { (void)x; (void)y; (void)w; (void)h; (void)out; return 0; }
void gl_renderer_diag(int *gpu_dirty, int pending[5], int pack[5]) { (void)gpu_dirty; (void)pending; (void)pack; if (gpu_dirty) *gpu_dirty = 0; if (pending) memset(pending, 0, 5 * sizeof(*pending)); if (pack) memset(pack, 0, 5 * sizeof(*pack)); }
uint64_t gl_renderer_coh_total(void) { return 0; }
int gl_renderer_coh_get(uint64_t seq, GlCohEvent *out) { (void)seq; (void)out; if (out) memset(out, 0, sizeof(*out)); return 0; }
uint64_t gl_renderer_pres_total(void) { return 0; }
int gl_renderer_pres_get(uint64_t seq, GlPresEvent *out) { (void)seq; (void)out; if (out) memset(out, 0, sizeof(*out)); return 0; }
int gl_renderer_perf_aggregate(int wide_filter, double out[18]) { (void)wide_filter; (void)out; if (out) memset(out, 0, 18 * sizeof(*out)); return 0; }
void gl_renderer_set_ws_ablate(int mode) { (void)mode; }
int gl_renderer_get_ws_ablate(void) { return 0; }
uint64_t gl_renderer_perf_prim_split(double *out_tex_frac) { (void)out_tex_frac; if (out_tex_frac) *out_tex_frac = 0; return 0; }
void gl_renderer_note_wide_triangle_recovery(int enabled) { (void)enabled; }
uint64_t gl_renderer_wide_triangle_recovery_count(void) { return 0; }
int gl_renderer_projective_supported(void) { return 0; }
void gl_renderer_draw_projected_triangle(const PSXProjectedVertex vertices[3], uint16_t texpage, uint16_t clut_x, uint16_t clut_y, int raw, int semi, int perspective) { (void)vertices; (void)texpage; (void)clut_x; (void)clut_y; (void)raw; (void)semi; (void)perspective; }
void gl_renderer_batch_diag(uint64_t out[9]) { (void)out; if (out) memset(out, 0, 9 * sizeof(*out)); }
int gl_renderer_batch_sites(int kind, int *lines, uint64_t *counts, int cap) { (void)kind; (void)lines; (void)counts; (void)cap; return 0; }
void gl_renderer_set_texture_window_batching(int on) { (void)on; }
int gl_renderer_get_texture_window_batching(void) { return 0; }
int gl_renderer_render_thread_start(int max_frames) { (void)max_frames; return 0; }
void gl_renderer_render_thread_stop(void) {  }
int gl_renderer_render_thread_active(void) { return 0; }
void gl_renderer_render_thread_frame_boundary(void) {  }
void gl_renderer_render_thread_sync(const char *reason) { (void)reason; }
int gl_renderer_render_thread_json(char *out, size_t cap) { (void)out; (void)cap; return stub_json(out, (size_t)cap, "\"active\":0"); }
void gl_renderer_set_present_thread(int on, int slots) { (void)on; (void)slots; }
int gl_renderer_present_thread_active(void) { return 0; }
int gl_renderer_present_thread_json(char *out, size_t cap) { (void)out; (void)cap; return stub_json(out, (size_t)cap, "\"present_thread\":{\"active\":0}"); }
int gl_renderer_fbo_peek_deferred(int x, int y, int w, int h, uint16_t *out) { (void)x; (void)y; (void)w; (void)h; (void)out; return 0; }
void gl_renderer_ring_capture(uint32_t frame, int wide, int base_x, int disp_y, int disp_h, int cx, int cy, int cw, int ch) { (void)frame; (void)wide; (void)base_x; (void)disp_y; (void)disp_h; (void)cx; (void)cy; (void)cw; (void)ch; }
int gl_renderer_get_wide_fast(void) { return 0; }
int gl_renderer_vram_diff(uint32_t *count, int bbox[4], int samples[8][2], uint16_t samples_px[8][2]) { (void)count; (void)bbox; (void)samples; (void)samples_px; if (count) *count = 0; if (bbox) memset(bbox, 0, 4 * sizeof(*bbox)); if (samples) memset(samples, 0, 8 * sizeof(*samples)); if (samples_px) memset(samples_px, 0, 8 * sizeof(*samples_px)); return 0; }
int psx_mod_openxr_enable(int enabled) { (void)enabled; return 0; }
int psx_mod_openxr_begin(uint32_t width, uint32_t height, double units_per_meter) { (void)width; (void)height; (void)units_per_meter; return 0; }
int psx_mod_openxr_view(uint32_t eye, PSXModRenderView *view) { (void)eye; (void)view; if (view && view->struct_size == sizeof(*view)) { memset(view, 0, sizeof(*view)); view->struct_size = sizeof(*view); } return 0; }
int psx_mod_openxr_end(int pair_rendered) { (void)pair_rendered; return 0; }
int psx_mod_openxr_quad(double distance_m, double width_m, double height_m) { (void)distance_m; (void)width_m; (void)height_m; return 0; }
int psx_mod_openxr_surface(const PSXModOpenXRSurface *surface) { (void)surface; return 0; }
int psx_mod_openxr_native_surface(double distance_m, double width_m, double units_per_meter) { (void)distance_m; (void)width_m; (void)units_per_meter; return 0; }
void psx_mod_openxr_recenter(void) {  }
int psx_mod_openxr_input(PSXModOpenXRInput *input) { (void)input; if (input && input->struct_size == sizeof(*input)) { memset(input, 0, sizeof(*input)); input->struct_size = sizeof(*input); } return 0; }
int psx_mod_openxr_hands(PSXModOpenXRHands *hands) { (void)hands; if (hands && hands->struct_size == sizeof(*hands)) { memset(hands, 0, sizeof(*hands)); hands->struct_size = sizeof(*hands); hands->age_ms = UINT32_MAX; } return 0; }
