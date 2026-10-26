# SPDX-License-Identifier: MIT
"""Private accepted-source differential checks; never serializes game bytes."""
import argparse
import copy
import json
from pathlib import Path
import struct
import build_component as b
import test_native as t


def run(files):
    blobs,contract,pairs,proof=b.authenticate(files)
    raw=blobs['SLPS_025.30'];checks=0
    for depth in (0,2,15):
        for idx in (179,180,181):
            for kind,pointer in [('async_','s0'),('sync','t0')]:
                mem=t.active(depth);candidate=t.invoke(mem,kind,index=idx)
                reference=copy.deepcopy(candidate)
                reference.r[t.R[pointer]]=0x801C0000
                reference.put_bytes(0x801C0000,blobs['EFFECT.BIN.header2048'])
                outputs=[]
                for machine in (candidate,reference):
                    # Real native parser instructions, not duplicated equations.
                    for pc in range(0x80058E04,0x80059148,4):
                        machine.code[pc]=b.word(raw,pc)
                    machine.r[t.R['a2' if kind=='async_' else 't1']]=3
                    machine.put(0x80150D5C,1)
                    if kind=='async_':
                        machine.run({0x800585A0})
                        outputs.append((machine.r[t.R['s0']],machine.r[t.R['s3']],machine.r[t.R['s2']]))
                    else:
                        machine.run({0x80058724})
                        sp=machine.r[t.R['sp']]
                        outputs.append(tuple(machine.r[t.R[r]] for r in ('a0','a1','a2','a3'))+
                                       tuple(machine.get(sp+o) for o in (16,20,24)))
                b.need(outputs[0]==outputs[1],'Original parser differential')
                lo,hi=pairs[idx-179]
                if kind=='async_':b.need(outputs[0][:2]==(hi-lo+4,lo+idx*8),'Original async offset/size')
                else:b.need(outputs[0][2]==lo+idx*8 and outputs[0][4]==hi-lo+4,'Original sync offset/size')
                checks+=1
    return dict(input_proof=proof,private_original_parser_differential_cases=checks,
                generated_code_sha256=b.sha(t.G['code']),
                native_CD_SDK_DMA_executed=False,game_runtime_verified=False,
                wall_clock_speed_measured=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--files',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.files),indent=2))
