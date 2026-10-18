#!/usr/bin/env python3
"""Hash-check additive notification splices and emit the authored title bridge.

Default verifies in memory. Explicit --output emits unlinked sources only into
an absent directory under --private-root. Requires runtime host v4 to link.
Never emits generated C to stdout.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re

HERE=Path(__file__).resolve().parent
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
DISPATCH_SHA='4d220cf5836f0ffdc60cfe56514ddf9dd8a15b00e588975ea5a54a04df4563a8'
# Authored implementation and already-tested coordinator/host ABI are fixed.
# Filled with exact source identities for this recipe revision below.
AUTHOR_PINS = {'game_notifications.h': '666b6bd948807dadd78157f6093e467dd7b9e5286992c359fc6168efe216563c', 'title_decoder.h': 'e9a9fa23ee52aa60966613318b354af1d7391b8068c93aba97ce1fdc4a4aaffb', 'title_decoder.cpp': '8945d7ce446473343d20f136d55d4bdf45771157a6adadb27346a0e317e6bbe3', 'runtime_bridge.cpp': '72e43f51dd7fdde611c7c5a646745f655482d0ce257bbe486b453e87d24159c7', '../visual-skip-scope/visual_skip_scope.h': 'bc39f6bc16ff3d216e1959397acb363a1f57b870b04497d477e6308e6b5fc2d4', '../visual-skip-scope/visual_skip_scope.cpp': '7106b482f5927d9efe04fcd66f800e2524b2df574d3c5b8a3daedd907d2f2b0f', '../visual-skip-runtime-v4/srw_visual_skip_host.h': '24f988274f612ffcd299b771ffec9b50dba61c9bbc6fafe6458ac4aee398fa7c'}
EMIT = {
    'game_notifications.h':'game_notifications.h',
    'title_decoder.h':'title_decoder.h',
    'title_decoder.cpp':'srw_visual_title_decoder.cpp',
    'runtime_bridge.cpp':'srw_visual_runtime_bridge.cpp',
    '../visual-skip-scope/visual_skip_scope.h':'visual_skip_scope.h',
    '../visual-skip-runtime-v4/srw_visual_skip_host.h':'srw_visual_skip_host.h',
}
PINS={
 115:'6606ac758a3822cd453e68a44f041c35d972909858689b666c39d18d06daf985',
 122:'864c863127580188b567a2af8e802f887bbc04ddced9f8423c84e864de443002',
 123:'15e36e2cf24eb88a4fe1092b91a3bf4df4205241373b42b82afb2c8452d3bb28',
 137:'25b851136b5eb18524ba1f626e5c00a25b1410014981474417b774c9d4f83683',
 158:'d3712670f63dfeb887dc73a0397f0e9a079a06b12c65c08d9c614b9e8659fb7b',
}
# Each tuple: shard, exact C owner, anchor kind/address/count, event, args.
SITES=[
 (115,'func_8005499C','slice','8005499C',17,'INPUT_BEGIN','0u','0u'),
 (115,'func_8005499C','slice','800549E0',13,'INPUT_PORT_BEGIN','cpu->gpr[15]','0u'),
 (115,'func_8005499C','instruction','800549FC',0,'INPUT_HEADER','cpu->gpr[3]','cpu->gpr[2]'),
 (115,'func_8005499C','slice','80054A14',11,'INPUT_VALID_BRANCH','cpu->gpr[15]','0u'),
 (115,'func_8005499C','instruction','80054A38',0,'INPUT_WORD','cpu->gpr[4]','cpu->gpr[15]'),
 (115,'func_8005499C','slice','80054BB4',8,'INPUT_PUBLISH','cpu->gpr[15]','0u'),
 (122,'func_80069850','slice','80069850',19,'VM_ROOT_RESET','0u','0u'),
 (122,'func_80069AAC','return','80069AEC',0,'VM_DISPATCH','_jt_80069AEC','0u'),
 (122,'psx_alias_body_80069AAC','return','80069AEC',0,'VM_DISPATCH','_jt_80069AEC','0u'),
 (122,'func_80069AAC','slice','80069AF4',3,'VM_RETURN','cpu->gpr[2]','0u'),
 (122,'psx_alias_body_80069AAC','slice','80069AF4',3,'VM_RETURN','cpu->gpr[2]','0u'),
 (123,'func_8006A72C','slice','8006A72C',12,'CONFIRM_ENTER','0u','0u'),
 (123,'func_8006A72C','instruction','8006A7A8',0,'CONFIRM_OR','cpu->gpr[2]','0u'),
 (158,'func_800D5638','slice','800D5660',25,'ANIMATION_BEGIN','0u','0u'),
 (137,'func_800957A8','slice','800957A8',28,'COMMIT_ENTER','0u','0u'),
 (137,'func_800957A8','return','80095DA4',0,'COMMIT_TAIL','_jt_80095DA4','0u'),
]
def sha(b):return hashlib.sha256(b).hexdigest()
def require(b,msg):
    if not b:raise ValueError(msg)
def function_span(text,name):
    marker='void '+name+'('
    require(text.count(marker)==1,'ambiguous owner '+name)
    start=text.index(marker);end=text.find('\n}\n',start)
    require(end>=0,'missing owner end '+name)
    return start,end+3

def insertion(text,site):
    _,owner,kind,pc,count,event,a,b=site
    lo,hi=function_span(text,owner);body=text[lo:hi]
    if kind=='slice':
        anchor=f'    if (psx_slice_block(cpu, 0x{pc}u, {count}u, 0)) return;\n#endif\n'
    elif kind=='instruction':
        anchor=f'#ifdef PSX_COSIM\n    cosim_instr(0x{pc}u);\n#endif\n'
    else:
        anchor=f'    psx_check_interrupts_at(cpu, _jt_{pc});\n'
    require(body.count(anchor)==1,'ambiguous/missing anchor '+owner+'/'+pc)
    pos=lo+body.index(anchor)+(0 if kind=='return' else len(anchor))
    if kind=='return':
        prefix=body[:body.index(anchor)]
        require(f'uint32_t _jt_{pc} = ' in prefix,'missing latched target '+pc)
        require(prefix.endswith('    psx_cyc_bb_defer_flush();\n#endif\n'),'missing pre-tail flush '+pc)
    if event=='CONFIRM_OR':
        code='    if (srw_visual_game_confirm(cpu, '+a+') == 1) cpu->gpr[16] |= 0x0020u;\n'
    else:
        code=f'    srw_visual_game_note(cpu, SRW_VISUAL_{event}, {a}, {b});\n'
    tag=owner+'_'+pc+'_'+event
    return pos,f'/* SRW_VISUAL_INSERT_BEGIN {tag} */\n'+code+f'/* SRW_VISUAL_INSERT_END {tag} */\n'

def strip_insertions(text):
    return re.sub(r'/\* SRW_VISUAL_INSERT_BEGIN ([^\n]+) \*/\n.*?/\* SRW_VISUAL_INSERT_END \1 \*/\n','',text,flags=re.S)

def prepare(generated,boot):
    for relative,digest in AUTHOR_PINS.items():
        require(sha((HERE/relative).read_bytes())==digest,'unapproved authored dependency '+relative)
    require(sha(boot.read_bytes())==BOOT_SHA,'unapproved BOOT identity')
    dispatch=(generated/'SLPS_025.30_dispatch.c').read_bytes()
    require(sha(dispatch)==DISPATCH_SHA,'unapproved dispatch identity')
    result={};metadata=[]
    for shard,digest in PINS.items():
        name=f'SLPS_025.30_full_{shard}.c';raw=(generated/name).read_bytes()
        require(sha(raw)==digest,'unapproved shard identity '+name)
        text=raw.decode();require('srw_visual_game_' not in text,'already patched')
        sites=[s for s in SITES if s[0]==shard]
        inserts=[insertion(text,s) for s in sites]
        include='#include "SLPS_025.30_decls.h"\n'
        require(text.count(include)==1,'declaration include')
        extra='''/* SRW_VISUAL_INSERT_BEGIN declarations */
#include "game_notifications.h"
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Visual notification recipe requires static native without COSIM or PGXP
#endif
/* SRW_VISUAL_INSERT_END declarations */
'''
        inserts.append((text.index(include)+len(include),extra))
        require(len({p for p,_ in inserts})==len(inserts),'overlapping insertion sites')
        patched=text
        for pos,code in sorted(inserts,reverse=True):patched=patched[:pos]+code+patched[pos:]
        require(strip_insertions(patched)==text,'original byte sequence changed')
        result[name]=patched.encode()
        for site in sites:
            _,owner,kind,pc,count,event,a,b=site
            lo,hi=function_span(text,owner)
            metadata.append({'shard':name,'owner':owner,'pc':pc,'kind':kind,'event':event,
                             'owner_sha256':sha(text[lo:hi].encode())})
    for relative,name in EMIT.items():result[name]=(HERE/relative).read_bytes()
    return result,{'schema':'srw3-visual-game-notification-recipe-v6',
        'status':'unlinked_title_bridge_fakehost_tested_no_guest_execution',
        'boot_sha256':BOOT_SHA,'dispatch_sha256':DISPATCH_SHA,
        'input_pins':{f'SLPS_025.30_full_{k}.c':v for k,v in PINS.items()},
        'sites':metadata,'original_bytes_recoverable':True,
        'authored_dependency_pins':AUTHOR_PINS,
        'requires_runtime':'visual-skip-runtime v4 timeline-serial and static title-health and separate cancel APIs, one scope object',
        'compile_cpp':['srw_visual_title_decoder.cpp','srw_visual_runtime_bridge.cpp'],
        'do_not_duplicate_runtime_object':'srw_visual_skip_scope.cpp',
        'outputs':{n:sha(b) for n,b in result.items()}}

def materialize(generated,boot,out,private_root):
    generated=generated.resolve();out=out.resolve();private_root=private_root.resolve()
    require(private_root in out.parents,'output must be under explicitly selected private root')
    require(out!=generated and generated not in out.parents and out not in generated.parents,
            'output must be separate from generated input')
    require(not out.exists(),'output must not exist')
    outputs,meta=prepare(generated,boot)
    out.mkdir(parents=True)
    for name,data in outputs.items():(out/name).write_bytes(data)
    (out/'notification-manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--generated',type=Path,required=True)
    a.add_argument('--boot',type=Path,required=True)
    a.add_argument('--output',type=Path)
    a.add_argument('--private-root',type=Path)
    args=a.parse_args()
    if args.output:
        require(args.private_root is not None,'--private-root required for emission')
        meta=materialize(args.generated,args.boot,args.output,args.private_root)
    else:_,meta=prepare(args.generated,args.boot)
    print(json.dumps(meta,indent=2))
if __name__=='__main__':main()
