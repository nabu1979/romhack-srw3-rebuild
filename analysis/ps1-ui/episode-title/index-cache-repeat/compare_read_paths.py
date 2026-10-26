# SPDX-License-Identifier: MIT
"""Count modeled original-header-path selections, never disk reads or time."""
import json
import test_native as t
n=t.n
OLD=n.m.generate()


def legacy(mem,kind,pc=None,index=179):
    c=t.m.Machine(OLD,kind+'_entry',memory=mem)
    if kind=='scope':c.r[t.R['v0']]=n.START if pc is None else pc;c.load=(t.R['v1'],0x80)
    if kind=='async':
        c.r[t.R['s1']],c.r[t.R['s4']]=17,index;c.load=(t.R['s0'],t.MASK)
    if kind=='fill':
        for r,v in dict(v0=0,s5=17,s2=189,s3=t.MASK,s4=3,s6=3,s7=0x801C0000).items():c.r[t.R[r]]=v
    c.run(dict(scope=[0x80069D38],async_=[0x80058E04],fill=[0x800589C4,0x80058894])['async_' if kind=='async' else kind])
    return c


def compare():
    before=t.state();after=t.state()
    seed=t.m.Machine(OLD,'scope_entry',memory=before)
    seed.put(n.m.ARENA,n.m.MAGIC);seed.put(n.m.ARENA+60,n.m.CANARY)
    seed.put(0x8013BD3C,0x8019B9C0);seed.put(0x8019B9D0,255,1);seed.put(0x8019B9D2,1,1)
    rows=[]
    for label,depth in [('initial_start',0),('same_start_again',0),('later_context',2),('after_root_interruption',15)]:
        if label=='after_root_interruption':t.invoke(after,'root')
        t.put(after,n.VM_DEPTH,depth)
        for i in range(depth):t.put(after,n.VM_PREFIX+4*i,0x80013000+4*i)
        legacy(before,'scope');t.invoke(after,'scope')
        legacy(before,'fill');t.fill(after)
        counts=[1,1] # Header189 remains original in both versions.
        for idx in (179,180,181):
            counts[0]+=legacy(before,'async',index=idx).r[t.R['s0']]==t.MASK
            counts[1]+=t.invoke(after,'async_',index=idx).r[t.R['s0']]==t.MASK
        legacy(before,'scope',pc=0x80010C77);t.invoke(after,'scope',pc=n.END)
        rows.append(dict(scenario=label,baseline_header_paths=counts[0],candidate_header_paths=counts[1]))
    return dict(schema='srw3-index-header-path-model-v1',rows=rows,
                total_baseline=sum(x['baseline_header_paths'] for x in rows),
                total_candidate=sum(x['candidate_header_paths'] for x in rows),
                disk_reads_measured=False,elapsed_time_measured=False,
                interpretation='Emitted local-pointer choices only; no CD/SDK/game scheduler execution. Each eligible scope retains first header and all payload/consumer paths.')

if __name__=='__main__':print(json.dumps(compare(),indent=2))
