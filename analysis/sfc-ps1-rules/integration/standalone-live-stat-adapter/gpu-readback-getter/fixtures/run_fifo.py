#!/usr/bin/env python3
import argparse,json,struct,sys
sys.dont_write_bytecode=True
import common as C
import cases
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--review-receipt');p.add_argument('--cases',nargs='*');a=p.parse_args()
root=(C.HERE/a.output).resolve();C.need(root.is_relative_to(C.HERE)and not root.exists(),'fresh output only');build=C.spec(a.review_receipt);root.mkdir()
sources={n:C.sha(C.HERE/n)for n in ('common.py', 'run_fifo.py', 'cases.py', 'fifo_fixture.lua', 'fifo_gate.lua')};before=C.protect();C.dump(root/'protected-before.json',before);results=[]
selected=[c for c in cases.configs()if not a.cases or c['name']in a.cases]
for case in selected:
 d=root/case['name'];d.mkdir();cfg=cases.fixture(case,build['kind']);(d/'config.lua').write_text('return '+C.lua(cfg)+'\n');C.dump(d/'input.json',cfg);(d/'self-authored-mips.bin').write_bytes(struct.pack('<'+'I'*len(cfg['code']),*cfg['code']))
 r=C.launch(d,'fifo_fixture.lua',build);r['name']=case['name'];results.append(r);print(case['name'],r['returncode'],r['timeout'],flush=True)
 if r['returncode']!=0 or r['timeout']or'evidence'not in r:break
C.need(all(C.sha(C.HERE/n)==h for n,h in sources.items()),'fixture sources changed during run');C.need(C.sha(build['binary'])==build['binary_sha256'],'binary changed during run');after={p:C.sha(p)for p in before};C.dump(root/'protected-after.json',after)
summary={'all_processes_completed':len(results)==len(selected)and all(r['returncode']==0 and not r['timeout']and'evidence'in r for r in results),'protected_unchanged':before==after,'source_sha256':{p.name:C.sha(p)for p in(C.HERE/'common.py',C.HERE/'run_fifo.py',C.HERE/'cases.py',C.HERE/'fifo_fixture.lua',C.HERE/'fifo_gate.lua')},'no_game_media_opened':True,'game_instruction_runs':0,'results':results,'build':build};C.dump(root/'summary.json',summary)
C.need(before==after and summary['all_processes_completed'],'FIFO run failed')
