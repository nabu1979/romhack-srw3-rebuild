#!/usr/bin/env python3
"""Private authored PS1 native-route splice recipe. No new license grant.

Original input bytes remain reproducible by removing marked insertions.
Generated game code is emitted only below a fresh private directory.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def sha(b): return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v: raise ValueError(m)
def build():
    p=ROOT/'public/visual-skip-game-recipe-v6/prepare_game.py'
    need(sha(p.read_bytes())=='89ad6ec9781f38e3db5e6d33cc7cb8da66206ea93dfd69a3cc2775ef803d4854','base recipe pin')
    spec=importlib.util.spec_from_file_location('pinned_game_recipe',p)
    base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
    gen=ROOT/'private/project/generated'
    need(sha((ROOT/'private/project/disc/SLPS_025.30').read_bytes())==base.BOOT_SHA,'BOOT pin')
    need(sha((gen/'SLPS_025.30_dispatch.c').read_bytes())==base.DISPATCH_SHA,'dispatch pin')
    pins={k:v for k,v in base.PINS.items() if k!=158}
    pins[148]='3d70fb835e6799a249493d3d22653ffbf78000db25c82ced04b8a86ac3df9db5'
    out={};sites=[]
    for shard,pin in pins.items():
        name=f'SLPS_025.30_full_{shard}.c';raw=(gen/name).read_bytes()
        need(sha(raw)==pin,'original shard pin '+name);text=raw.decode();ins=[]
        for site in base.SITES:
            if site[0]!=shard:continue
            pos,code=base.insertion(text,site)
            code=code.replace('srw_visual_game_note','srw_native_skip_note').replace('srw_visual_game_confirm','srw_native_skip_confirm')
            ins.append((pos,code));sites.append({'shard':shard,'owner':site[1],'pc':site[3],'event':site[5]})
        if shard==123:
            lo,hi=base.function_span(text,'func_8006B64C')
            anchor='    if (psx_slice_block(cpu, 0x8006B6B4u, 8u, 0)) return;\n#endif\n'
            body=text[lo:hi];need(body.count(anchor)==1,'player anchor')
            pos=lo+body.index(anchor)+len(anchor)
            ins.append((pos,'/* SRW_NATIVE_BEGIN player */\n    if (srw_native_skip_player_confirm(cpu) == 1) cpu->gpr[4] |= 0x0020u;\n/* SRW_NATIVE_END player */\n'))
        if shard==148:
            lo,hi=base.function_span(text,'func_800B9ED4')
            anchor='    int _bc_800B9EFC = (cpu->gpr[2] == cpu->gpr[0]);  /* save branch cond before delay slot */\n'
            body=text[lo:hi];need(body.count(anchor)==1,'branch anchor')
            pos=lo+body.index(anchor)+len(anchor)
            ins.append((pos,'/* SRW_NATIVE_BEGIN branch */\n    if (srw_native_skip_branch(cpu) == 1) _bc_800B9EFC = 0;\n/* SRW_NATIVE_END branch */\n'))
        include='#include "SLPS_025.30_decls.h"\n';need(text.count(include)==1,'include')
        ins.append((text.index(include)+len(include),'/* SRW_NATIVE_BEGIN declarations */\n#include "native_notifications.h"\n#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)\n#error Native route requires static native non-PGXP execution\n#endif\n/* SRW_NATIVE_END declarations */\n'))
        need(len({p for p,_ in ins})==len(ins),'overlapping sites')
        changed=text
        for pos,code in sorted(ins,reverse=True):changed=changed[:pos]+code+changed[pos:]
        restored=re.sub(r'/\* SRW_NATIVE_BEGIN ([^\n]+) \*/\n.*?/\* SRW_NATIVE_END \1 \*/\n','',changed,flags=re.S)
        need(base.strip_insertions(restored)==text,'original bytes changed')
        out[name]=changed.encode()
    out['native_notifications.h']=(HERE/'native_notifications.h').read_bytes()
    return out,{'schema':'srw-private-native-route-recipe-v1','input_pins':{str(k):v for k,v in pins.items()},'sites':sites,'outputs':{n:sha(b) for n,b in out.items()},'original_bytes_recoverable':True,'runtime_tested':False}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args();out,report=build()
    if args.output:
        dest=args.output.absolute();need(dest==dest.resolve() and ROOT/'private' in dest.parents and not dest.exists(),'fresh private output')
        dest.mkdir(parents=True)
        for n,b in out.items():(dest/n).write_bytes(b)
        (dest/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
