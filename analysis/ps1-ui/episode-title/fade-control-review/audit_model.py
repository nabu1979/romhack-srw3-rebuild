#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only review of a supplied handler model; outputs only aggregate evidence.

Supply all private inputs via command-line arguments. No emulator or media write.
The supplied model's ordinary report is redirected into the review work directory.
"""
import argparse, ast, contextlib, hashlib, importlib.util, io, json, struct, sys
from pathlib import Path

def need(value, reason):
    if not value:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def reject(fn, label):
    try:
        fn()
    except (ValueError, AssertionError):
        return label
    raise ValueError('Negative control accepted: '+label)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',type=Path,required=True)
    p.add_argument('--exe',type=Path,required=True)
    p.add_argument('--reference',type=Path,required=True)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    source=a.model.read_bytes()
    need(not any(isinstance(n,ast.Assert) for n in ast.walk(ast.parse(source))),'Optimization-sensitive assert remains')
    spec=importlib.util.spec_from_file_location('reviewed_model',a.model)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.EXE=a.exe;m.RUN=a.reference;m.ROOT=a.work
    out=a.work/'episode-title/fade-control/public/static-validation.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        m.main()
    result=json.loads(out.read_text())
    need(result['passed'] and result['expected_vm_yield_reduction']==45,'Expected static result')
    b=a.exe.read_bytes();base=struct.unpack_from('<I',b,0x18)[0]
    patches=m.PATCH46|m.PATCH47
    need(len(patches)==5 and len(m.PATCH46)==3 and len(m.PATCH47)==2,'Five exact instruction sites')
    changed=[]
    for addr,(before,after) in patches.items():
        need(struct.unpack_from('<I',b,addr-base+0x800)[0]==before,'Original instruction mismatch')
        changed += [addr+i for i,(x,y) in enumerate(zip(before.to_bytes(4,'little'),after.to_bytes(4,'little'))) if x!=y]
    need(len(changed)==10,'Exactly ten changed instruction bytes')
    need(result['cases']['candidate46']['calls']==3 and result['cases']['candidate47']['calls']==2 and result['cases']['candidate_following46']['calls']==3,'3/2/3 protocol')
    ram=(a.reference/'background-entry.ram').read_bytes()
    observed=(a.reference/'before-title.ram').read_bytes()
    failures=[]
    wrong=dict(m.PATCH46);x=next(iter(wrong));_,after=wrong[x];wrong[x]=(0,after)
    failures.append(reject(lambda:m.HandlerModel(ram,wrong),'original_word'))
    saved=m.EXE
    class FakeExe:
        def read_bytes(self):
            data=bytearray(b);data[-1]^=1;return bytes(data)
    m.EXE=FakeExe()
    failures.append(reject(lambda:m.HandlerModel(ram,{}),'original_exe_hash'))
    m.EXE=saved
    model=m.HandlerModel(ram,{})
    failures.append(reject(lambda:model.read(0x80200000),'read_range'))
    failures.append(reject(lambda:model.write(0x80200000,0),'write_range'))
    model.code=lambda *args,**kwargs: (1<<26)|(2<<16)
    failures.append(reject(lambda:model.call(0x800D9954),'unsupported_regimm_branch'))
    model=m.HandlerModel(ram,{})
    model.steps=2999999
    failures.append(reject(lambda:model.call(0x800D9954),'instruction_bound'))
    candidate=m.one(ram,46,True,0)
    stock=m.one(ram,46,False,0)
    need(m.palette(candidate.ram)==m.palette(stock.ram),'Same-source terminal palette')
    zero=dict(m.PATCH46);zero[0x800D99E0]=(0x24020100,0x24020000)
    wrong=m.HandlerModel(ram,zero).run(0x800D9954,0x80010C7E,b'\x46\x10',0)
    need(m.palette(wrong.ram)!=m.palette(stock.ram),'Coefficient-zero negative control')
    bad47=dict(m.PATCH47);del bad47[0x800D9C58]
    wrong=m.HandlerModel(observed,bad47).run(0x800D9B48,0x801C182F,b'\x47\x10',1)
    need(any(int(x['flags_low'],16)&1==0 for x in wrong.trace),'Display-mask negative control')
    changed_source=bytearray(m.one(observed,47,True,1).ram)
    changed_source[0x19C002:0x19C004]=b'\xff\xff'
    bad46=dict(m.PATCH46);del bad46[0x800D99B8]
    wrong=m.HandlerModel(changed_source,bad46).run(0x800D9954,0x80010C90,b'\x46\x10',1)
    proper=m.HandlerModel(changed_source,m.PATCH46).run(0x800D9954,0x80010C90,b'\x46\x10',1)
    need(m.palette(wrong.ram)!=m.palette(proper.ram),'Following46 rebuild negative control')
    summary={'passed':True,'optimization_level':sys.flags.optimize,'model_sha256':sha(source),'original_exe_sha256':sha(b),'model_report_sha256':sha(out.read_bytes()),'checks':{'explicit_runtime_guards':True,'five_patch_words':True,'twenty_instruction_bytes_ten_differing_bytes':True,'target_call_counts':[3,2,3],'expected_yield_reduction':45,'native_coefficient16_endpoint':True,'next_fade_rebuild_required':True,'display_bit_preserved':True},'guard_negative_controls':failures,'semantic_negative_controls':['coefficient0','skipped_following46_rebuild','display_disabled'],'limits':['A bounded original-instruction model, not GPU/audio/real-hardware proof.','Palette equality is conditional on an equal source palette; elapsed-frame palette cycling may differ.']}
    a.output.write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
