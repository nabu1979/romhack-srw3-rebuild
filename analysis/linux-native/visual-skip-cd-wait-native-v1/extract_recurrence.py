#!/usr/bin/env python3
"""Extract private, hash-pinned original bodies for a pure synthetic recurrence test."""
from pathlib import Path
import hashlib,json,re
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PINS={
 'private/project/generated/SLPS_025.30_full_172.c':'283e5031e65bdaefd3fe18b5185fb5db7c2af40762b0443d12849b4f99d4eecd',
 'private/project/generated/SLPS_025.30_full_173.c':'643ee2de054b19bec84e2b7bdba81bc30176fedf09faabab333d026146258a80',
 'private/project/generated/SLPS_025.30_dispatch.c':'4d220cf5836f0ffdc60cfe56514ddf9dd8a15b00e588975ea5a54a04df4563a8',
 'private/psxrecomp-visual-wait-v3/runtime/src/memory.c':'e55ae9f7611c9b104121052fda61ba0f0732d0b92f1583ca59ba97e72e6b9177',
 'private/psxrecomp-visual-wait-v3/runtime/src/psx_icache.c':'d22ffe2bc12c49d87fa6094742bfb6d1cbdd849e902b6595d8ab35b16c40aa17',
 'private/psxrecomp-visual-wait-v3/runtime/src/interrupts.c':'be2b86c0b34206160338df2cf4ddfba28a2490c7b7d0c6d12151d8ffdbad5405',
 'private/psxrecomp-visual-wait-v3/runtime/include/psx_cyc.h':'ce8622933e7321b7dadc945cc4a0c03a2232c8df18421aaee8be31a6c61f36b2',
 'private/psxrecomp-visual-wait-v3/runtime/include/psx_cycles.h':'d52d4390d5735810fb9cf126f2f6bd4c27358a9f330d6dd1a29df7357f6f9bdc'}
def body(t,signature):
 s=t.index(signature);b=t.index('{',s);depth=1;i=b+1
 while depth:
  depth+=(t[i]=='{')-(t[i]=='}');i+=1
 return t[s:i]+'\n'
def prepare():
 data={}
 for n,h in PINS.items():
  b=(ROOT/n).read_bytes()
  if hashlib.sha256(b).hexdigest()!=h:raise ValueError('source identity: '+n)
  data[n]=b.decode()
 shard='\n'.join(data[n] for n in PINS if 'full_17' in n)
 names=['func_800FCE70','func_800FCE94','func_800FCE9C','func_800FCEA8','func_800FCFD4','func_800FD1D4','func_800FEA00']
 out={}
 out['recurrence_generated.inc']='\n'.join('void '+n+'(CPUState*);' for n in names+['func_800FCF0C'])+'\n'+''.join(body(shard,'void '+n+'(') for n in names)
 memory=data['private/psxrecomp-visual-wait-v3/runtime/src/memory.c']
 # Select the original debug-build charge helper, not the no-debug fast variant.
 start=memory.index('#else\nstatic inline void psx_load_charge_cycles')+len('#else\n')
 timing=body(memory[start:],'static inline void psx_load_charge_cycles(')
 for sig in ['static inline uint32_t psx_mmio_read_wait(', 'static inline void psx_cyc_readmem(', 'int psx_load_delay_enabled(', 'static inline void psx_cyc_load_timing(', 'uint32_t psx_cyc_load_word_slow(', 'uint16_t psx_cyc_load_half_slow(', 'uint8_t psx_cyc_load_byte(']:timing+=body(memory,sig)
 out['recurrence_timing.inc']=timing
 out['recurrence_icache.inc']=data['private/psxrecomp-visual-wait-v3/runtime/src/psx_icache.c']
 out['recurrence_dispatch_entry.inc']=body(data['private/psxrecomp-visual-wait-v3/runtime/src/interrupts.c'],'void psx_check_interrupts_dispatch_entry(')
 dest=HERE/'.build';dest.mkdir(exist_ok=True)
 for n,t in out.items():(dest/n).write_text(t)
 (dest/'recurrence-sources.json').write_text(json.dumps({'source_pins':PINS,'excerpts':{n:hashlib.sha256(t.encode()).hexdigest() for n,t in out.items()}},indent=2)+'\n')
if __name__=='__main__':prepare();print('PASS source-linked recurrence extraction identities')
