#!/usr/bin/env python3
"""Hash-checked authored adapter plus one completed original-return seam."""
from pathlib import Path
import argparse,hashlib,json,re
H=Path(__file__).resolve().parent;R=H.parents[1]
PINS={
'private/visual-skip-voice-palette-prepared-v1/runtime/semantic_runtime.cpp':'4b3fa1e87c7ea3ee32d7337da4b90d8b9dd5accc863c88fc8e4c06dbd0f61135',
'private/project/generated/SLPS_025.30_full_156.c':'9ceb52d31f726d2eb72f96b6cf6d454dcdb23eebe9ed8a62ee53158de0f2e760'}
OLD='    psx_check_interrupts_at(cpu, _jt_800D0DA8);\n    cpu->pc = _jt_800D0DA8; return;  /* CPS: jr $ra */'
NEW='''    /* SRW_HP_DRAIN_EDGE_BEGIN */
    { const uint32_t srw_drain_next = srw_semantic_drain_return(cpu, _jt_800D0DA8);
    psx_check_interrupts_at(cpu, srw_drain_next);
    cpu->pc = srw_drain_next; return; }
    /* SRW_HP_DRAIN_EDGE_END */'''
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def insert(s,a,b):
 req(s.count(a)==1,'anchor cardinality');return s.replace(a,a+'\n/* SRW_HP_DRAIN_BEGIN */\n'+b+'\n/* SRW_HP_DRAIN_END */\n')
def strip(s):return re.sub(r'\n/\* SRW_HP_DRAIN_BEGIN \*/\n.*?\n/\* SRW_HP_DRAIN_END \*/\n','',s,flags=re.S)
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);out=p.parse_args().output.absolute()
 req(R/'private' in out.parents and out==out.resolve() and not out.exists(),'fresh private output required')
 for n,h in PINS.items():req(sha(R/n)==h,'input identity '+n)
 original=(R/list(PINS)[0]).read_text();s=insert(original,'#include "semantic_runtime.h"','#include "drain_core.hpp"')
 s=insert(s,'void psx_write_byte(unsigned,unsigned char);','void psx_write_half(unsigned,unsigned short);')
 s=insert(s,'using namespace srw::semantic_skip;','void drain_reset() noexcept;\nvoid drain_report() noexcept;')
 s=insert(s,'battle=0;terminal=false;second_ready=false;','drain_reset();')
 s=insert(s,'terminal=true;event("normal-terminal");','drain_report();')
 s+='\n/* SRW_HP_DRAIN_BEGIN */\n'+(H/'drain_runtime.inc').read_text()+'\n/* SRW_HP_DRAIN_END */\n'
 req(strip(s)==original,'adapter inverse')
 old=(R/list(PINS)[1]).read_text();g=insert(old,'#include "SLPS_025.30_decls.h"','#ifdef __cplusplus\nextern "C" {\n#endif\nunsigned srw_semantic_drain_return(const CPUState*,unsigned);\n#ifdef __cplusplus\n}\n#endif')
 start=g.index('void func_800D0B98(');end=g.index('\nvoid ',start+1);body=g[start:end];req(body.count(OLD)==1,'single completed return');g=g[:start]+body.replace(OLD,NEW)+g[end:]
 req(strip(g.replace(NEW,OLD))==old,'shard inverse')
 for token in ['psx_cyc_step(', 'psx_cyc_bb_defer_flush(', 'psx_slice_block(', 'psx_icache_fetch(', 'psx_store_cycle_barrier(', 'cpu->write_half(']:req(g.count(token)==old.count(token),'unchanged original timing/store count')
 req(re.findall(r'/\* 0x[0-9A-Fa-f]+: 0x[0-9A-Fa-f]+ \*/',g)==re.findall(r'/\* 0x[0-9A-Fa-f]+: 0x[0-9A-Fa-f]+ \*/',old),'all original instruction comments')
 outputs={'runtime/semantic_runtime.cpp':s,'runtime/drain_core.hpp':(H/'drain_core.hpp').read_text(),'game/SLPS_025.30_full_156.c':g}
 out.mkdir();(out/'runtime').mkdir();(out/'game').mkdir()
 for n,s in outputs.items():(out/n).write_text(s)
 protected={str(R/n):h for n,h in PINS.items()}
 for n in ['prepare.py','drain_core.hpp','drain_runtime.inc']:protected[str(H/n)]=sha(H/n)
 m={'schema':'srw-hp-drain-prepare-v1','protected_inputs':protected,'outputs':{n:sha(out/n) for n in outputs},'original_source_inverse':True,'original_instruction_timing_memory_sites_preserved':True,'direct_guest_writes_or_calls_in_adapter':False,'guest_value_logging':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('prepared',out)
if __name__=='__main__':main()
