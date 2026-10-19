#!/usr/bin/env python3
"""Private authored test recipe; no new third-party license grant.
Retains all upstream license text. Only host controller scheduling is changed.
"""
from pathlib import Path
import hashlib,json
PIN='d33dbc7e7669bf8463744d46c8fce706f1b16fd836eb617739fe239fb7922379'
PATCHES=[
('static uint64_t s_input_route_start_frame = 0;', 'static uint64_t s_input_route_start_frame = 0;\nstatic int s_srw_input_route_on_load = 0;'),
('void debug_server_note_savestate_loaded(void)\n{', '''void debug_server_note_savestate_loaded(void)
{
    /* Private test-only route: original pad getter consumes the segments. */
    if (s_srw_input_route_on_load && s_input_route_count) {
        s_srw_input_route_on_load = 0;
        s_input_route_index = 0;
        s_input_route_remaining = s_input_route[0].frames;
        s_input_route_start_frame = 0;
        s_input_route_active = 1;
    }'''),
('    if (s_input_route_active) {\n        send_err(id, "input route is active"); return;', '    if (s_input_route_active || s_srw_input_route_on_load) {\n        send_err(id, "input route is active or armed"); return;'),
('static void handle_input_route_start(int id, const char *json)\n{', '''static void handle_input_route_start(int id, const char *json)
{
    const int on_load = json_get_int(json, "on_load", 0);
    if ((on_load != 0 && on_load != 1) ||
        (on_load && json_get_int(json, "at_frame", 0) != 0)) {
        send_err(id, "on_load must be 0 or 1 and cannot use at_frame"); return;
    }'''),
('    s_input_route_active = 1;\n    send_fmt(', '    s_srw_input_route_on_load = on_load;\n    s_input_route_active = !on_load;\n    send_fmt('),
('    return s_input_route_active || s_input_override >= 0 ||', '    return s_srw_input_route_on_load || s_input_route_active || s_input_override >= 0 ||'),
]
def transform(text):
 assert hashlib.sha256(text.encode()).hexdigest()==PIN
 for old,new in PATCHES:
  assert text.count(old)==1,old
  text=text.replace(old,new)
 for name in ['clear','stop']:
  old=f'static void handle_input_route_{name}(int id, const char *json)\n{{\n    (void)json;'
  assert text.count(old)==1
  text=text.replace(old,old+'\n    s_srw_input_route_on_load = 0;')
 return text

def main():
 root=Path(__file__).resolve().parents[2]
 src=root/'private/skip-recovery-v1/runtime/debug_server.c'
 out=root/'private/input-replay-v1';out.mkdir(exist_ok=True)
 text=transform(src.read_text());dest=out/'debug_server.c'
 if dest.exists():assert dest.read_text()==text
 else:dest.write_text(text)
 meta={'schema':'srw-private-input-replay-v1','source_sha256':PIN,'output_sha256':hashlib.sha256(text.encode()).hexdigest(),'purpose':'One original controller sequence begins after successful ordinary savestate load. No guest memory or RNG writes.','default_changed':False,'game_tested':False}
 (out/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta))
if __name__=='__main__':main()
