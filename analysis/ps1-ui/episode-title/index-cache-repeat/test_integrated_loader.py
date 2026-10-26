# SPDX-License-Identifier: MIT
"""Actual candidate wrapper+core/initializer instructions with BIOS/CRC stubs.

Pass --support containing the existing independent mips_model.py. No emulator.
"""
import argparse
import json
from pathlib import Path
import struct
import zlib
import build_component as b


def run(files,model_path):
    model_file=Path(model_path)/'mips_model.py'
    model=b.module(model_file,'repeat_loader_machine')
    blobs,old,pairs,_=b.authenticate(files)
    g=b.n.emit(pairs,root_target=b.ROOT_TARGET,init_target=b.INIT_TARGET,header_frame_delta=b.FRAME_DELTA)
    core=bytearray(blobs['SKIP.BIN']);off=b.n.BASE-0x80200000;core[off:off+len(g['code'])]=g['code'];core=bytes(core)
    patches=[(pc,pre,0x08000000|(g['labels']['root']>>2&0x3FFFFFF) if pc==0x80069850 else new) for pc,pre,new in old['patches']]
    for pc,name,delay in [(0x80058DFC,'async',0x8C700000),(0x80059044,'sync',0x8C680000),(0x800589BC,'header',0),(0x80069D30,'scope',0x90430000)]:
        patches.extend([(pc,b.word(blobs['SLPS_025.30'],pc),0x08000000|(g['labels'][name]>>2&0x3FFFFFF)),(pc+4,b.word(blobs['SLPS_025.30'],pc+4),delay)])
    l=b.loader();contract=l.make_contract(blobs['SLPS_025.30'],b.PINS['SLPS_025.30'],core,patches,0x80200000,0x80210000,g['labels']['init'])
    wrapper=l.generate(contract,target_name='SLPS_025.30;1');rows=wrapper['rows']
    result=[]
    for fault in ('none','two_mib','last_preimage'):
        class Machine(model.Machine):
            def canonical(self,address):
                if 0xA0000000<=address<0xA0800000:
                    return 0x80000000+(address-0xA0000000)%(0x200000 if fault=='two_mib' else 0x800000)
                return address
            def put(self,address,value,size=4):return super().put(self.canonical(address),value,size)
            def get(self,address,size=4):return super().get(self.canonical(address),size)
        code={r['pc']:r['word'] for r in rows}
        code.update({0x80200000+i:struct.unpack_from('<I',core,i)[0] for i in range(0,len(core),4)})
        c=Machine(code,l.BASE);c.r[29]=0x801FFF00;c.r[31]=0x80004000;initial=c.r[:]
        for i,value in enumerate(wrapper['exe'][2048:]):c.put(l.STAGING+i,value,1)
        for addr in range(0x80210000,0x80220000,4):c.put(addr,0xA5A5A5A5)
        probes=[(wrapper['labels']['probe_word']|0x20000000)+i*0x200000 for i in range(4)]
        for i,addr in enumerate(probes):c.put(addr,0x31415926+i)
        saved=[c.get(a) for a in probes]
        names={'cdrom:\\SLPS_025.30;1':blobs['SLPS_025.30'],'cdrom:\\SKIP.BIN;1':core}
        fd={};nextfd=3;opened=[];irq=1;flushes=0;steps=0;mutated=False
        while c.pc not in (contract['entry'],wrapper['labels']['diagnostic_stop']):
            steps+=1;b.need(steps<500000,'Integrated loader bound')
            if c.pc==g['labels']['init']:
                b.need(flushes==1 and irq==0,'Init follows verified copy/cache flush before publication')
                b.need(bytes(c.get(0x80200000+i,1) for i in range(len(core)))==core,'Loaded actual core bytes before execution')
            if fault=='last_preimage' and c.pc==wrapper['labels']['preimage_loop'] and not mutated:
                c.put(contract['patches'][-1][0],0xBAD);mutated=True
            if c.pc in (0xA0,0xB0,wrapper['labels']['crc32']):
                b.need(c.pending_load is None,'BIOS/stub pending load');ra=c.r[31];args=c.r[4:7];value=0
                if c.pc==wrapper['labels']['crc32']:
                    value=zlib.crc32(bytes(c.get(args[0]+i,1) for i in range(args[1])))
                elif c.pc==0xA0:
                    b.need(c.r[9]==0x44,'Flush selector');flushes+=1
                else:
                    b.need(irq==1,'Original read critical state');selector=c.r[9]
                    if selector==0x32:
                        name='';ptr=args[0]
                        while c.get(ptr,1):name+=chr(c.get(ptr,1));ptr+=1
                        opened.append(name);value=-1
                        if name in names:value=nextfd;fd[nextfd]=[name,0];nextfd+=1
                    elif selector==0x34:
                        b.need(args[1]+args[2]<=0x80200000,'BIOS reads only low RAM')
                        name,pos=fd[args[0]];data=names[name][pos:pos+args[2]]
                        if 'SKIP' in name:b.need(args[1]==l.STAGING and args[2]<=32768,'Chunk staging contract')
                        for i,x in enumerate(data):c.put(args[1]+i,x,1)
                        fd[args[0]][1]+=len(data);value=len(data)
                    elif selector==0x36:del fd[args[0]]
                    else:raise ValueError('Unknown BIOS selector')
                for r in [1,*range(2,16),24,25]:c.r[r]=0xCAFE0000+r
                c.r[2]=value&0xFFFFFFFF;c.r[31]=ra;c.pc=ra;c.next_pc=ra+4
            elif c.code[c.pc]==12:
                selector=c.r[4]
                if selector==1:c.r[2]=irq;irq=0
                elif selector==2:irq=1
                else:raise ValueError('Unknown syscall')
                c.pc=c.next_pc;c.next_pc+=4
            else:c.step()
        stores=[x for x in c.writes if x[0] in {p[0] for p in patches}]
        b.need(not c.load_hazards and not fd,'No load hazards/open files')
        b.need(len(stores)==(30 if fault=='none' else 0),'All-or-none hook publication')
        b.need([c.get(a) for a in probes]==saved,'Restoring capability probe')
        b.need(c.pc==contract['entry'] and irq==1,'Original target/critical-state handoff')
        b.need(all(c.r[l.R[r]]==initial[l.R[r]] for r in l.PRESERVE+['sp']),'Loader preserved ABI')
        if fault=='none':
            b.need(all(c.get(pc)==new for pc,pre,new in patches),'Exact runtime hook values')
            b.need(all(c.get(b.n.STATE+off)==0 for off in range(0,b.n.STATE_BYTES,4)),'New state initialized')
        if fault=='two_mib':b.need(not any('SKIP' in name for name in opened),'2MiB skips core I/O')
        result.append(dict(fault=fault,patch_stores=len(stores),flushes=flushes,steps=steps,load_hazards=0))
    return dict(schema='srw3-index-integrated-loader-model-v1',passed=True,cases=result,
                wrapper_sha256=b.sha(wrapper['exe']),core_sha256=b.sha(core),
                actual_core_init_executed=True,independent_model_sha256=b.sha(model_file.read_bytes()),
                BIOS_and_CRC_stubbed=True,game_runtime_verified=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--files',type=Path,required=True);p.add_argument('--support',type=Path,default=b.UI/'opening-telop/native-fastforward-review')
    a=p.parse_args();print(json.dumps(run(a.files,a.support),indent=2))
