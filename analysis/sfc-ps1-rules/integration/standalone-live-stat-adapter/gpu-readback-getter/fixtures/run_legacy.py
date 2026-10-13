#!/usr/bin/env python3
import argparse,json,struct,sys
sys.dont_write_bytecode=True
import common as C
import legacy_run_fixtures as L
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--review-receipt');a=p.parse_args()
root=(C.HERE/a.output).resolve();C.need(root.is_relative_to(C.HERE)and not root.exists(),'fresh output only');build=C.spec(a.review_receipt);root.mkdir()
sources={n:C.sha(C.HERE/n)for n in ('common.py', 'run_legacy.py', 'legacy_fixture.lua', 'legacy_run_fixtures.py')};before=C.protect();C.dump(root/'protected-before.json',before);results=[]
for mode in('chcr_pre_pause','otc_native_pause','gpu_native_pause','events','range_data','range_exec'):
 d=root/mode;d.mkdir();cfg=L.fixture(mode);(d/'config.lua').write_text('return '+C.lua(cfg)+'\n');C.dump(d/'input.json',cfg);(d/'self-authored-mips.bin').write_bytes(struct.pack('<'+'I'*len(cfg['code']),*cfg['code']))
 r=C.launch(d,'legacy_fixture.lua',build);r['mode']=mode;results.append(r);print(mode,r['returncode'],r['timeout'],flush=True)
C.need(all(C.sha(C.HERE/n)==h for n,h in sources.items()),'fixture sources changed during run');C.need(C.sha(build['binary'])==build['binary_sha256'],'binary changed during run');after={p:C.sha(p)for p in before};C.dump(root/'protected-after.json',after)
summary={'all_processes_completed':all(r['returncode']==0 and not r['timeout']and'evidence'in r for r in results),'protected_unchanged':before==after,'source_sha256':{p.name:C.sha(p)for p in(C.HERE/'common.py',C.HERE/'run_legacy.py',C.HERE/'legacy_fixture.lua',C.HERE/'legacy_run_fixtures.py')},'no_game_media_opened':True,'game_instruction_runs':0,'results':results,'build':build};C.dump(root/'summary.json',summary)
C.need(before==after and summary['all_processes_completed'],'legacy run failed')
