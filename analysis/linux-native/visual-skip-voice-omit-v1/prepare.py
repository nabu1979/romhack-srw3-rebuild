#!/usr/bin/env python3
"""Source-pinned single producer-edge omission; original behavior recoverable exactly."""
from pathlib import Path
import argparse,hashlib,json,re
H=Path(__file__).resolve().parent;R=H.parents[1]
PINS={
'private/visual-skip-semantic-voice-prepared-v1/runtime/semantic_runtime.cpp':'0808c1f3e5b0a4bf17d5fb0ac1b4fb2d2f1bff9a1527e19782a623fabacd52ab',
'private/visual-game-admission-v3/SLPS_025.30_full_158.c':'3fa91c0c457e224f41c626e450c5aca10771111c28447ef8fb1cdfff33963df4',
'private/project/disc/SLPS_025.30':'2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'}
OLD='    psx_check_interrupts_at(cpu, 0x80055410u);\n    cpu->pc = 0x80055410u; return;  /* CPS jal -> 0x80055410 */'
NEW='''    /* SRW_VOICE_OMIT_EDGE_BEGIN */
    { const uint32_t srw_voice_next = srw_semantic_omit_voice_enqueue(cpu) ? 0x800D40A8u : 0x80055410u;
    psx_check_interrupts_at(cpu, srw_voice_next);
    cpu->pc = srw_voice_next; return; }
    /* SRW_VOICE_OMIT_EDGE_END */'''
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def insert(s,a,b):
 req(s.count(a)==1,'anchor cardinality');return s.replace(a,a+'\n/* SRW_VOICE_OMIT_BEGIN */\n'+b+'\n/* SRW_VOICE_OMIT_END */\n')
def strip(s):return re.sub(r'\n/\* SRW_VOICE_OMIT_BEGIN \*/\n.*?\n/\* SRW_VOICE_OMIT_END \*/\n','',s,flags=re.S)
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.absolute()
 req(R/'private' in out.parents and out==out.resolve() and not out.exists(),'fresh private output required')
 for n,h in PINS.items():req(sha(R/n)==h,'input identity '+n)
 original=(R/list(PINS)[0]).read_text();s=insert(original,'#include <cstring>','#include <cerrno>')
 s=insert(s,'namespace {','void voice_omit_reset() noexcept;\nvoid voice_omit_report() noexcept;')
 # Preserve the original synchronization statement and append host counter reset within its branch.
 anchor='battle=0;terminal=false;second_ready=false;'
 s=insert(s,anchor,'voice_omit_reset();')
 anchor='terminal=true;event("normal-terminal");'
 s=insert(s,anchor,'voice_omit_report();')
 s=s+'\n/* SRW_VOICE_OMIT_BEGIN */\n'+(H/'voice_omit.inc').read_text()+'\n/* SRW_VOICE_OMIT_END */\n'
 req(strip(s)==original,'adapter exact inverse')
 old=(R/list(PINS)[1]).read_text();g=insert(old,'#include "SLPS_025.30_decls.h"',
 '#ifdef __cplusplus\nextern "C" {\n#endif\nint srw_semantic_omit_voice_enqueue(const CPUState*);\n#ifdef __cplusplus\n}\n#endif')
 start=g.index('void func_800D3DEC(');end=g.index('\nvoid func_',start+1);body=g[start:end];req(body.count(OLD)==1,'one source producer edge');g=g[:start]+body.replace(OLD,NEW)+g[end:]
 req(strip(g.replace(NEW,OLD))==old,'shard exact inverse')
 # Every original instruction/comment, cycle/flush operation and pre-call instruction remains.
 req(re.findall(r'/\* 0x[0-9A-Fa-f]+: 0x[0-9A-Fa-f]+ \*/',g)==re.findall(r'/\* 0x[0-9A-Fa-f]+: 0x[0-9A-Fa-f]+ \*/',old),'original instruction identities')
 for token in ['psx_cyc_step(', 'psx_cyc_bb_defer_flush(', 'psx_slice_block(', 'psx_icache_fetch(']:req(g.count(token)==old.count(token),'unchanged timing primitive count')
 outputs={'runtime/semantic_runtime.cpp':s,'game/SLPS_025.30_full_158.c':g}
 protected={str(R/n):h for n,h in PINS.items()}
 for p in [H/'voice_omit.inc',Path(__file__)]:protected[str(p)]=sha(p)
 out.mkdir();(out/'runtime').mkdir();(out/'game').mkdir()
 for n,s in outputs.items():(out/n).write_text(s)
 m={'schema':'srw-voice-omit-source-v1','protected_inputs':protected,'outputs':{n:sha(out/n) for n in outputs},'exact_original_inverse':True,'original_timing_primitives_preserved':True,'new_guest_logging':False,'original_settings_preserved':True,'new_guest_writes':False,'intentional_effect':'omit a qualified subset of future D3DEC voice creation calls; no existing request discarded'}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m),flush=True)
if __name__=='__main__':main()
