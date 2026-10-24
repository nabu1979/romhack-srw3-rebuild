# SPDX-License-Identifier: MIT
"""Actual emitted MIPS CRC executed in the existing delay/load-aware host model."""
import argparse,hashlib,importlib,json,random,sys,zlib
from pathlib import Path
import resident_loader as l
class Counter:
    def __init__(self):self.count=0
    def append(self,_):self.count+=1

def check(g,data,model):
    stop=0x81234560;regs=[0]*32;regs[4]=0x80400000;regs[5]=len(data);regs[31]=stop
    m=model.Machine({x['pc']:x['word'] for x in g['rows']},g['labels']['crc32'],regs);m.executed=Counter()
    for x in g['rows']:m.put(x['pc'],x['word'])
    for i,v in enumerate(data):m.put(0x80400000+i,v,1)
    while m.pc!=stop:m.step()
    assert m.r[2]==zlib.crc32(data) and not m.load_hazards
    assert m.executed.count==21*len(data)+9,(len(data),m.executed.count)
    return m.executed.count

def run(support,plan,boot,core):
    sys.path.insert(0,str(support));model=importlib.import_module('mips_model')
    c=json.loads(Path(plan).read_text())['loader_contract'];g=l.generate(c,target_name='SLPS_025.30;1')
    rng=random.Random(92831);data=[b'',b'123456789',bytes(range(256))]+[rng.randbytes(n) for n in (1,7,31,255,1024)]
    results=[]
    for i,b in enumerate(data):results.append({'case':f'known_random_{i}','bytes':len(b),'instructions':check(g,b,model)})
    for name,path in [('boot',boot),('core',core)]:
        b=Path(path).read_bytes();n=check(g,b,model)
        # Changed input must not satisfy its original CRC; no stubbing of CRC code.
        bad=bytearray(b);bad[len(b)//2]^=1;check(g,bytes(bad),model);assert zlib.crc32(bad)!=zlib.crc32(b)
        results.append({'case':name,'bytes':len(b),'instructions':n,'corrupt_crc_differs':True})
    return {'schema':'startup-nibble-crc-focused-v1','status':'PASS','cases':results,'code_data_bytes':g['code_data_bytes'],'old_instructions_per_byte':72,'new_instructions_per_byte':21,'runtime_seconds_measured':False,'bios_game_execution':False}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--support',required=True);a.add_argument('--plan',required=True);a.add_argument('--boot',required=True);a.add_argument('--core',required=True);o=a.parse_args();print(json.dumps(run(o.support,o.plan,o.boot,o.core),indent=2))
