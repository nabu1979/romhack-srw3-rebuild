#!/usr/bin/env python3
"""New recovery recipe: retain prior input pins, explicitly use a NEW coordinator.

Private authored implementation; no third-party license grant. Does not pretend
that the absent historical coordinator hashes have been reproduced. Game-derived
outputs are restricted to an absent directory below this project's private root.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
COORDINATOR_PINS={'visual_skip_scope.h': '4045a96fc14ee4742322b4e9c82c93cb3672b559320e2bc5ddafcd1882d24144', 'visual_skip_scope.cpp': '111c9c7629836697921243586b037f57df4a7c04c683d44179eb0f0b1b0d36f6'}
LEGACY_PINS={'public/visual-skip-runtime-v4/debug_input_pending.inc': '7f2fec18842ea39b084410a4a6a6da01249ac25db2db6d636e3a0a2c3da056ce', 'public/visual-skip-runtime-v4/drc_output_reset.h': '8ba30dd55ecb35c73ab9868d75cb8297cdd717f87002dc669f1195427d50c0ec', 'public/visual-skip-runtime-v4/host_output_scope.h': 'c8c83d0d7fd1f2fa9d7db927fa3a0a27d56f24a800a4bd02ccb3b184fa804a72', 'public/visual-skip-runtime-v4/prepare_runtime.py': 'a9845e82d1f75406487351d8169901631ebb19b7f0d11d70207627c2e6cff9c0', 'public/visual-skip-runtime-v4/runtime_host.inc': '45e7402359c592b0f5d8c2b492fa66d3628c4201ca013d7d74d8f4b91e6da681', 'public/visual-skip-runtime-v4/srw_visual_skip_host.h': '24f988274f612ffcd299b771ffec9b50dba61c9bbc6fafe6458ac4aee398fa7c', 'public/visual-skip-runtime-v4/test_audit_output.py': 'de0878e706ae87af61d83c546eda34559d40dedc4b8e14162f89d1753ae56af4', 'public/visual-skip-runtime-v4/test_prepare_runtime.py': 'd1cbef558a8cbf2631f1df8b7e3e1e4ca4138f2c7fb0861239fb7a4aaa1e689b', 'public/visual-skip-runtime-v4/test_runtime_host.cpp': 'b287fb210a525cf23fccb1cca345e9674c6246e6ac1e26ea5214107625e9535b', 'public/visual-skip-game-recipe-v6/build_optimized_trial.py': 'c96ef904866756f6d973fa604a61998df772494af2b75c1bbc09fd834ca714fa', 'public/visual-skip-game-recipe-v6/game_notifications.h': '666b6bd948807dadd78157f6093e467dd7b9e5286992c359fc6168efe216563c', 'public/visual-skip-game-recipe-v6/prepare_game.py': '89ad6ec9781f38e3db5e6d33cc7cb8da66206ea93dfd69a3cc2775ef803d4854', 'public/visual-skip-game-recipe-v6/runtime_bridge.cpp': '72e43f51dd7fdde611c7c5a646745f655482d0ce257bbe486b453e87d24159c7', 'public/visual-skip-game-recipe-v6/test_prepare_game.py': 'afc0b2e348f93b9668a35294588d39b900b222a0e407aff5c432375f768a5a8f', 'public/visual-skip-game-recipe-v6/test_title_decoder.cpp': 'b33944d49fc23fcf7dffc5ae6b8300a643572061b5cc31f1d2108bc36bcfc687', 'public/visual-skip-game-recipe-v6/title_decoder.cpp': '8945d7ce446473343d20f136d55d4bdf45771157a6adadb27346a0e317e6bbe3', 'public/visual-skip-game-recipe-v6/title_decoder.h': 'e9a9fa23ee52aa60966613318b354af1d7391b8068c93aba97ce1fdc4a4aaffb'}
def sha(data): return hashlib.sha256(data).hexdigest()
def need(v,m):
    if not v: raise ValueError(m)
def module(package,name):
    p=ROOT/'public'/package/('prepare_'+name+'.py')
    need(str(p.relative_to(ROOT)) in LEGACY_PINS,'recipe has not been sealed')
    need(sha(p.read_bytes())==LEGACY_PINS[str(p.relative_to(ROOT))],'legacy recipe changed')
    spec=importlib.util.spec_from_file_location('_recovery_'+name,p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def prepare(out):
    out=out.absolute();need(out==out.resolve() and ROOT/'private' in out.parents and not out.exists(),'fresh private output required')
    need(len(COORDINATOR_PINS)==2,'coordinator review not sealed')
    coord=ROOT/'public/visual-skip-scope-recovery-v1'
    for n,h in COORDINATOR_PINS.items():need(sha((coord/n).read_bytes())==h,'new coordinator identity changed')
    for n,h in LEGACY_PINS.items():need(sha((ROOT/n).read_bytes())==h,'retained dependency changed '+n)
    rt=module('visual-skip-runtime-v4','runtime');gm=module('visual-skip-game-recipe-v6','game')
    src=ROOT/'private/psxrecomp-software';raw={}
    for n,h in rt.PINS.items():
        raw[n]=(src/n).read_bytes();need(sha(raw[n])==h,'baseline mismatch '+n)
    rh=rt.HERE
    result={
      'runtime/debug_server.c':rt.once(raw['runtime/src/debug_server.c'].decode(),'int debug_server_get_input_override(void)\n{',(rh/'debug_input_pending.inc').read_text()+'int debug_server_get_input_override(void)\n{').encode(),
      'runtime/debug_server.h':rt.once(raw['runtime/include/debug_server.h'].decode(),'int debug_server_get_input_override(void);','int debug_server_input_override_pending(void);\nint debug_server_get_input_override(void);').encode(),
      'runtime/main.cpp':rt.patch_main(raw['runtime/src/main.cpp'].decode()).encode(),
      'runtime/srw_visual_skip_scope.cpp':(coord/'visual_skip_scope.cpp').read_bytes(),
      'runtime/visual_skip_scope.h':(coord/'visual_skip_scope.h').read_bytes(),
      'runtime/srw_visual_skip_runtime_host.inc':(rh/'runtime_host.inc').read_bytes(),
    }
    for n in ['host_output_scope.h','drc_output_reset.h','srw_visual_skip_host.h']:result['runtime/'+n]=(rh/n).read_bytes()
    gen=ROOT/'private/project/generated';boot=ROOT/'private/project/disc/SLPS_025.30'
    need(sha(boot.read_bytes())==gm.BOOT_SHA,'boot mismatch')
    need(sha((gen/'SLPS_025.30_dispatch.c').read_bytes())==gm.DISPATCH_SHA,'dispatch mismatch')
    # Only the two explicitly superseded coordinator identities differ. Every
    # retained authored title/host dependency keeps the earlier exact pin.
    for n,h in gm.AUTHOR_PINS.items():
        if n.startswith('../visual-skip-scope/'):continue
        need(sha((gm.HERE/n).read_bytes())==h,'authored input mismatch '+n)
    for shard,h in gm.PINS.items():
        n=f'SLPS_025.30_full_{shard}.c';data=(gen/n).read_bytes();need(sha(data)==h,'generated input mismatch '+n)
        text=data.decode();need('srw_visual_game_' not in text,'already instrumented')
        inserts=[gm.insertion(text,s) for s in gm.SITES if s[0]==shard]
        inc='#include "SLPS_025.30_decls.h"\n';need(text.count(inc)==1,'include cardinality')
        extra='''/* SRW_VISUAL_INSERT_BEGIN declarations */
#include "game_notifications.h"
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Visual notification recipe requires static native without COSIM or PGXP
#endif
/* SRW_VISUAL_INSERT_END declarations */
'''
        inserts.append((text.index(inc)+len(inc),extra));need(len(set(p for p,c in inserts))==len(inserts),'overlap')
        patched=text
        for pos,code in sorted(inserts,reverse=True):patched=patched[:pos]+code+patched[pos:]
        need(gm.strip_insertions(patched)==text,'original bytes changed')
        result['game/'+n]=patched.encode()
    for n,dest in gm.EMIT.items():
        data=(coord/'visual_skip_scope.h').read_bytes() if n=='../visual-skip-scope/visual_skip_scope.h' else (gm.HERE/n).read_bytes()
        result['game/'+dest]=data
    out.mkdir()
    for n,data in result.items():
        p=out/n;p.parent.mkdir(exist_ok=True);p.write_bytes(data)
    manifest={'schema':'srw-ps1-visual-skip-recovery-v1','historical_coordinator_reproduced':False,'coordinator_pins':COORDINATOR_PINS,'legacy_recipe_pins':LEGACY_PINS,'runtime_input_pins':rt.PINS,'game_input_pins':gm.PINS,'original_guest_bytes_recoverable':True,'sfc_runtime_linked':False,'outputs':{n:sha(d) for n,d in result.items()}}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();m=prepare(a.output);print(json.dumps({'schema':m['schema'],'outputs':len(m['outputs'])}))
