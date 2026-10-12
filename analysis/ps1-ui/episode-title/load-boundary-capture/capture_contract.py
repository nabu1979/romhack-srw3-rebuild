# SPDX-License-Identifier: MIT
"""Original-code and output-boundary gates. Never executes the emulator."""
import hashlib, json, os, struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIVATE=HERE.parent/'private'
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BASE=ROOT/'episode-title/native-map-overlay/private/build-01'
# Full source spans are compared privately; only addresses, sizes and hashes leave here.
SPANS={
 'decoder':(0x80054538,0x80054830),
 'archive_reader':(0x80058724,0x80058bc8),
 'indexed_wrapper':(0x80058fe8,0x80059164),
 'whole_wrapper':(0x80059234,0x80059274),
 'init_handlers':(0x8008550c,0x80086d70),
 'pkom_handler':(0x8008b9e0,0x8008bbc4),
 'cd_control':(0x800fe0cc,0x800fe218),
 'cd_sector_copy':(0x800fe238,0x800fe278),
 'cd_msf_lba':(0x800fe2bc,0x800fe440),
 'cd_callbacks_and_read':(0x80100510,0x80100eb0),
 'gpu_api':(0x80104acc,0x80104ef0),
 'gpu_low_upload':(0x80106370,0x80106600),
 'gpu_queue':(0x80106940,0x80106b20),
 'gpu_sync':(0x80106fa0,0x80107180),
 'async_gate':(0x800ddb90,0x800ddbc4),
}
FUNCTIONS={
 0x80085550:'effect_init',0x8008b9e0:'pkom_init',0x80086244:'map_init',
 0x80058fe8:'indexed_read',0x80059234:'whole_read',0x80058724:'archive_read',
 0x80054538:'decode',0x800fe0cc:'cd_control',0x80100c10:'cd_read',
 0x80100dac:'cd_wait',0x80100888:'cd_start_or_retry',
 0x800fe238:'sector_copy',0x800fe258:'sector_copy_alt',
 0x80104d78:'gpu_load_image',0x80104dd8:'gpu_store_image',0x80104e38:'gpu_move_image',
 0x80104acc:'gpu_draw_sync',0x80106370:'gpu_low_upload',
 0x80106940:'gpu_queue',0x80106fa0:'gpu_low_sync',
}
POINTS={
 0x80054274:'exe_entry',0x80069d30:'vm_fetch',0x8008881c:'map_loop_stop',0x80095758:'battle_guard',
 0x80100544:'sector_callback',0x80100694:'sector_committed',0x801007f0:'sector_committed_alt',
 0x80100534:'handshake_clear',0x80100cd4:'handshake_timeout_clear',
 0x800589bc:'header_read_complete',0x80058b48:'payload_read_complete',
}
GATES={
 0x800589a8:0x0c040304,0x800589b4:0x0c04036b,
 0x80058b34:0x0c040304,0x80058b40:0x0c04036b,
 0x80059044:0x8c680000,0x8005904c:0x15020006,
 0x80054544:0xac4576c0,0x8005454c:0xac440004,
 0x8005481c:0xac64000c,0x80054820:0xac650008,0x80054824:0x00a21023,
 0x80054828:0x03e00008,0x8005482c:0xac620010,
 0x80100690:0xac820014,0x801007ec:0xae020014,0x80100530:0xae000024,
 0x80100cd0:0xae000024,0x80100d18:0xae130004,0x80100d20:0xae140000,
 0x80104af0:0x24843e78,0x80104b14:0x8c42003c,0x80104d90:0x24843ec8,
}
def need(v,s):
 if not v:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def word(b,a):return struct.unpack_from('<I',b,a-0x8000f800)[0]
def lua(x):
 if isinstance(x,bool):return 'true' if x else 'false'
 if isinstance(x,(int,float)):return str(x)
 if isinstance(x,str):return json.dumps(x)
 if isinstance(x,dict):return '{'+','.join('['+lua(k)+']='+lua(v)for k,v in x.items())+'}'
 if isinstance(x,list):return '{'+','.join(map(lua,x))+'}'
 raise TypeError(type(x))
def fresh(p):
 p=Path(os.path.abspath(p));need(p.resolve()==p and PRIVATE in p.parents and not os.path.lexists(p),'Fresh private unaliased output');return p

def inspect():
 original=ROOT/'private/inputs/ps1-extracted/boot.exe'
 native=BASE/'boot.exe'; observed=ROOT/'episode-title/japanese-title-audio/private/av-01/loaded-exe.payload'
 blobs=[p.read_bytes()for p in [original,native,observed]]
 o,n,r=blobs;need(sha(o)==EXE_SHA and o[:8]==b'PS-X EXE','Original EXE identity')
 need(word(o,0x80010be8)&0xffffff00==0x01008000,'First indexed-init command bytes')
 spans=[]
 for name,(a,z)in SPANS.items():
  b=o[a-0x8000f800:z-0x8000f800]
  need(b==n[a-0x8000f800:z-0x8000f800]==r[a-0x80010000:z-0x80010000],'Native/observed code differs: '+name)
  spans.append({'name':name,'start':a,'end_exclusive':z,'bytes':len(b),'sha256':sha(b)})
 gates=dict(GATES)
 for a in FUNCTIONS|POINTS:gates[a]=word(o,a)
 for a,w in GATES.items():need(word(o,a)==w,'Instruction gate '+hex(a))
 need(o[0x80053e78-0x8000f800:].startswith(b'DrawSync(%d)'), 'DrawSync diagnostic proof')
 need(word(o,0x8012a848)==0x8012a808,'GPU table')
 for offset,target in [(8,0x80106940),(0x20,0x80106370),(0x3c,0x80106fa0)]:need(word(o,0x8012a808+offset)==target,'GPU dispatch target')
 for p,b in zip([original,native,observed],blobs):need(sha(p.read_bytes())==sha(b),'Input changed')
 return {'schema':'srw3-load-boundary-plan-v1','original_sha256':sha(o),'native_sha256':sha(n),'spans':spans,'gates':gates,'functions':FUNCTIONS,'points':POINTS,
 'scope':{'begin_fetch':0x80010be9,'black_tail_end_fetch':0x80010c46,'stop_fetch':0x80010c77,'begin_excludes_previous_black_transition_seconds_approx':0.06},
 'runtime_executed':False,'decoder':{'start_input':0x801576c4,'end_input':0x801576cc,'start_output':0x801576c0,'end_output':0x801576c8,'output_size':0x801576d0},
 'header_read_ra':0x800589b0,'payload_read_ra':0x80058b3c,'sync_states':[0x80125984,0x80125994],'async_states':[0x80150d54,0x80150d50],
 'limits':['Redux guest cycles are not hardware wall-clock time.','Per-VSync observations preserve the active instrumented call stack; VSync helper calls are not trapped in their busy loops.','API timings include emulator device waiting and uninstrumented interrupts; remainder is not proven pure CPU.','No cache implementation and no new game RAM writes.']}
