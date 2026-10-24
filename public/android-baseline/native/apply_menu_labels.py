"""Remove desktop keyboard-only savestate hints in an isolated Android framework."""
from pathlib import Path
import argparse,hashlib
ap=argparse.ArgumentParser();ap.add_argument('--menu',type=Path,required=True);a=ap.parse_args();p=a.menu;t=p.read_text();old=t
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d8703a11fcb5801282f780d473cf1c985c611ee4108345bfd0796b0edb10333d', 'Unexpected original menu source'
header='''    host_keymap_label(HOST_KEYMAP_SAVE_STATE_MENU, key, sizeof(key));
    snprintf(buf, sizeof(buf), "%s MENU",
             key[0] ? key : "F7");'''
assert t.count(header)==1
t=t.replace(header,'''#if defined(__ANDROID__)
    snprintf(buf, sizeof(buf), "MENU");
#else
'''+header+'\n#endif')
footer='''    draw_text(s_panel, 32, 454, "KEYS: ARROWS SLOT  ENTER/L LOAD  SHIFT+ENTER/S SAVE  ESC BACK",
              0xFFB8BDC8u, 1);'''
assert t.count(footer)==1;t=t.replace(footer,'#if !defined(__ANDROID__)\n'+footer+'\n#endif')
# Existing D-pad / Cross-load / Square-save / Circle-back rows remain exact.
for literal in ['"SLOT"','"LOAD"','"SAVE"','"BACK"']:assert t.count(literal)==old.count(literal)
p.write_text(t);print('Android savestate labels updated; desktop and pad rows unchanged')
