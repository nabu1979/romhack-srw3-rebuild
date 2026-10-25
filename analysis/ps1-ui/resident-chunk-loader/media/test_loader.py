# SPDX-License-Identifier: MIT
"""Focused synthetic loader control-flow checks; not BIOS/runtime execution.

Uses the existing independent callback MIPS-I delay model supplied by --support.
CRC function is stubbed with stdlib zlib here; its unchanged source is inherited
from the previously tested wrapper, not newly claimed hardware evidence.
"""
import argparse
import importlib
import json
import struct
import sys
import zlib
import resident_loader as l

def run_cases(support, aux_length=65536, only_success=False):
    sys.path.insert(0,support);model=importlib.import_module('mips_model')
    body=bytes((i*17+3)&255 for i in range(2048));aux=bytes((i*13+7)&255 for i in range(aux_length))
    target=l.exe(body,0x80010000,0x80010000)
    c=dict(chunks=[dict(offset=i,size=len(aux[i:i+0x8000]),crc=zlib.crc32(aux[i:i+0x8000])) for i in range(0,len(aux),0x8000)],entry=0x80010000,gp=0,load=0x80010000,size=len(body),header_crc=zlib.crc32(target[:2048]),
           body_crc=zlib.crc32(body),aux_crc=zlib.crc32(aux),aux_size=len(aux),aux_base=0x80200000,
           header_fields=[l.word(target,o) for o in range(0x10,0x38,4)],
           patches=[(0x80010040,l.word(body,0x40),0x12345678),(0x80010044,l.word(body,0x44),0x87654321)],init_entry=None)
    g=l.generate(c);rows=g['rows'];results=[]
    for fault in (('none',) if only_success else ('none','missing_aux','short_aux','corrupt_aux','short_body','bad_header','last_preimage','two_mib','copy_corruption','second_corrupt','first_short')):
        class ProbeMachine(model.Machine):
            def canonical(self,address):
                if 0xa0000000<=address<0xa0800000:
                    return 0x80000000+((address-0xa0000000)%(0x200000 if fault=='two_mib' else 0x800000))
                return address
            def put(self,address,value,size=4):return super().put(self.canonical(address),value,size)
            def get(self,address,size=4):return super().get(self.canonical(address),size)
        m=ProbeMachine({r['pc']:r['word'] for r in rows},l.BASE)
        opened=[]
        m.r[29]=0x801fff00;m.r[31]=0x80002000
        initial=list(m.r)
        for i,b in enumerate(g['exe'][2048:]):m.put(l.word(g['exe'],0x18)+i,b,1)
        probes=[(g['labels']['probe_word']|0x20000000)+i*0x200000 for i in range(4)]
        for i,address in enumerate(probes):m.put(address,0x31415926+i)
        probe_before=[m.get(address) for address in probes]
        files={'cdrom:\\TARGET.EXE;1':target,'cdrom:\\SKIP.BIN;1':aux}
        if fault=='missing_aux':del files['cdrom:\\SKIP.BIN;1']
        if fault=='first_short':files['cdrom:\\SKIP.BIN;1']=aux[:32767]
        if fault=='second_corrupt':files['cdrom:\\SKIP.BIN;1']=aux[:32768]+b'X'+aux[32769:]
        if fault=='short_aux':files['cdrom:\\SKIP.BIN;1']=aux[:-1]
        if fault=='corrupt_aux':files['cdrom:\\SKIP.BIN;1']=b'X'+aux[1:]
        if fault=='short_body':files['cdrom:\\TARGET.EXE;1']=target[:-1]
        if fault=='bad_header':files['cdrom:\\TARGET.EXE;1']=b'X'+target[1:]
        fd={};nfd=3;irq=1;flush=0;mutated=False;steps=0
        while m.pc not in (c['entry'],g['labels']['diagnostic_stop']):
            steps+=1;assert steps<400000
            if fault=='copy_corruption' and m.pc==g['labels']['copied_crc_begin'] and not mutated:
                m.put(c['aux_base'],0xbad);mutated=True
            if fault=='last_preimage' and m.pc==g['labels']['preimage_loop'] and not mutated:
                m.put(c['patches'][-1][0],0xbad);mutated=True
            if m.pc in (0xa0,0xb0,g['labels']['crc32']):
                assert m.pending_load is None
                ra=m.r[31];args=m.r[4:7];result=0
                if m.pc==g['labels']['crc32']:
                    result=zlib.crc32(bytes(m.get(args[0]+i,1) for i in range(args[1])))
                elif m.pc==0xa0:
                    assert m.r[9]==0x44;flush+=1
                else:
                    assert irq==1
                    n=m.r[9]
                    if n==0x32:
                        name='';a=args[0]
                        while m.get(a,1):name+=chr(m.get(a,1));a+=1
                        opened.append(name);result=-1
                        if name in files:result=nfd;fd[nfd]=[name,0];nfd+=1
                    elif n==0x34:
                        assert args[1]+args[2]<=0x80200000, 'BIOS read must stay in low RAM'
                        name,pos=fd[args[0]]
                        if 'SKIP' in name:assert args[1]==l.STAGING and args[2]<=32768
                        chunk=files[name][pos:pos+args[2]]
                        for i,b in enumerate(chunk):m.put(args[1]+i,b,1)
                        fd[args[0]][1]+=len(chunk);result=len(chunk)
                    elif n==0x36:del fd[args[0]]
                    else:raise AssertionError('BIOS selector')
                for r in [1,*range(2,16),24,25]:m.r[r]=0xcafe0000+r
                m.r[2]=result&0xffffffff;m.r[31]=ra;m.pc=ra;m.next_pc=ra+4
            elif m.code[m.pc]==12:
                n=m.r[4]
                if n==1:m.r[2]=irq;irq=0
                elif n==2:irq=1
                else:raise AssertionError('syscall')
                m.pc=m.next_pc;m.next_pc+=4
            else:m.step()
        stores=[x for x in m.writes if x[0] in {p[0] for p in c['patches']}]
        success=fault=='none'
        assert len(stores)==(len(c['patches']) if success else 0)
        assert not m.load_hazards and not fd
        assert all(m.get(x['pc'])==x['word'] for x in rows if x['pc']!=g['labels']['probe_word']), 'Header/staging cannot overwrite code/data'
        assert [m.get(address) for address in probes]==probe_before
        if fault=='two_mib':assert not any('SKIP' in n for n in opened)
        entered=m.pc==c['entry']
        assert entered==(fault not in ('short_body','bad_header'))
        if entered:
            assert irq==1
            assert all(m.r[l.R[r]]==initial[l.R[r]] for r in l.PRESERVE+['sp'])
        if success:assert flush==2 and all(m.get(p[0])==p[2] for p in c['patches'])
        results.append(dict(fault=fault,target_entered=entered,patch_stores=len(stores),flushes=flush,probe_words_restored=True,aux_opened=any('SKIP' in n for n in opened)))
    return dict(aux_length=aux_length,schema='resident-chunk-loader-focused-v1',status='PASS',cases=results,runtime_validated=False,crc_stubbed=True,bios_high_ram_reads=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--support',required=True)
    args=p.parse_args();result=run_cases(args.support)
    result['size_boundaries']=[run_cases(args.support,n,True) for n in (32768,32772)]
    print(json.dumps(result,indent=2))
