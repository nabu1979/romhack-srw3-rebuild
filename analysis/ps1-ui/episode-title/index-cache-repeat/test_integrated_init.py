# SPDX-License-Identifier: MIT
"""Execute the actual retained+new initializer chain, not a stub.

This is still an instruction model; no BIOS/CD/emulator scheduling is run.
"""
import argparse
import json
from pathlib import Path
import struct
import build_component as b
import test_native as t


def run(files):
    blobs,old,pairs,proof=b.authenticate(files)
    g=b.n.emit(pairs,root_target=b.ROOT_TARGET,init_target=b.INIT_TARGET,header_frame_delta=b.FRAME_DELTA)
    core=bytearray(blobs['SKIP.BIN']);off=b.n.BASE-0x80200000;core[off:off+len(g['code'])]=g['code']
    rows=[dict(pc=0x80200000+i,word=struct.unpack_from('<I',core,i)[0]) for i in range(0,len(core),4)]
    generated=dict(rows=rows,bootstrap_rows=[],labels={})
    machines=[]
    for entry in (b.INIT_TARGET,g['labels']['init']):
        c=t.m.Machine(generated,entry,seed=19)
        c.put_bytes(0x80200000,core)
        # Nonzero metadata makes missing initialization visible.
        c.put_bytes(0x80210000,bytes([0xA5])*0x10000)
        original=c.snapshot();c.run({original['r'][t.R['ra']]},limit=100000)
        for r in ('sp','ra','gp','s0','s1','s2','s3','s4','s5','s6','s7','fp'):
            b.need(c.r[t.R[r]]==original['r'][t.R[r]],'Integrated init ABI '+r)
        machines.append(c)
    baseline,candidate=machines
    for addr in range(0x80210000,0x80220000):
        if b.n.STATE<=addr<b.n.STATE+b.n.STATE_BYTES:
            b.need(candidate.get(addr,1)==0,'New state initialized')
        else:b.need(candidate.get(addr,1)==baseline.get(addr,1),'Retained external state behavior unchanged')
    b.need(candidate.get_bytes(0x80200000,len(core))==core,'Init does not modify code/pairs')
    # Follow new root through actual retained root adapter; original effect once.
    root=t.m.Machine(generated,g['labels']['root'],seed=23,memory=candidate.mem)
    root.put(b.n.ROOT_SLOT,b.n.ROOT_VALUE);root.put(0x80205100,4)
    root.put(b.n.STATE+b.n.GEN,99);root.put(b.n.STATE+b.n.ACT,1)
    root.put(b.n.STATE+b.n.VALID,99);root.put(b.n.STATE+b.n.PENDING,99)
    original=root.snapshot();root.run({0x80069858})
    b.need(root.get(0x80205100)==0 and root.get(b.n.STATE+b.n.GEN)==99,'Retained root owner clear and generation preserved')
    b.need(all(root.get(b.n.STATE+off)==0 for off in (b.n.ACT,b.n.VALID,b.n.PENDING)),'Index root clear')
    want=original['r'][:];want[t.R['v0']]=b.n.ROOT_VALUE
    b.need(root.r==want,'Exact root replay ABI')
    b.need(root.trace.count(b.ROOT_TARGET)==1,'Existing root adapter executes once')
    return dict(schema='srw3-index-integrated-init-v1',actual_baseline_init_executed=True,
                actual_new_and_old_init_chain_executed=True,non_index_metadata_identical=True,
                actual_root_adapter_chained_once=True,all_code_pairs_unchanged=True,
                source_code_sha256=b.sha(g['code']),core_sha256=b.sha(core),
                baseline_init_instructions=baseline.step_count,candidate_init_instructions=candidate.step_count,
                root_instructions=root.step_count,game_runtime_verified=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--files',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.files),indent=2))
