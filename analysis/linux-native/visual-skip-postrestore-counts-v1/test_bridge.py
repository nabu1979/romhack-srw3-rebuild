#!/usr/bin/env python3
from pathlib import Path
import subprocess,os,json,re
import prepare
H=Path(__file__).resolve().parent;R=H.parents[1];B=H/'.build';P=R/'private/visual-skip-postrestore-counts-prepared-v1'
f=R/'public/visual-skip-game-recipe-v6/test_title_decoder.cpp';prepare.req(prepare.sha(f)=='b33944d49fc23fcf7dffc5ae6b8300a643572061b5cc31f1d2108bc36bcfc687','fixture pin')
(B/'bridge_fixture.cpp').write_text(f.read_text().split('#ifdef SRW_TEST_RUNTIME_BRIDGE\nint main(){')[0]+(H/'test_bridge.inc').read_text())
cmd=['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-Wpedantic','-DSRW_TEST_RUNTIME_BRIDGE','-I'+str(P),'-I'+str(R/'private/visual-skip-semantic-prepared-v6/runtime'),'-I'+str(R/'private/psxrecomp-bullseye/runtime/include'),str(B/'bridge_fixture.cpp'),str(P/'srw_visual_runtime_bridge.cpp'),str(P/'srw_visual_title_decoder.cpp'),str(R/'public/visual-skip-scope/visual_skip_scope.cpp'),'-o',str(B/'bridge')]
subprocess.run(cmd,check=True);runs=[]
for v in ['1','0','01','']:
 env=os.environ.copy();env.pop('PSX_SRW_VISUAL_SCOPE_AUDIT',None);env['PSX_SRW_POSTRESTORE_COUNTS']=v
 p=subprocess.run([str(B/'bridge')],env=env,capture_output=True,text=True,check=True)
 expected=['[srw-postrestore-counts] immediate=1 pending=0 completion=0 valid=1 incomplete=0 capped=0','[srw-postrestore-counts] immediate=0 pending=1 completion=1 valid=1 incomplete=0 capped=0','[srw-postrestore-counts] immediate=0 pending=1 completion=0 valid=0 incomplete=1 capped=0'] if v=='1' else []
 prepare.req(p.stderr.splitlines()==expected,'fixed exact output '+v);runs.append({'setting':v,'stdout':p.stdout.strip(),'summary_lines':len(expected)})
(H/'bridge-validation.json').write_text(json.dumps({'schema':'srw-postrestore-counts-bridge-v1','runs':runs,'new_guest_execution':False,'errno_preserved':True,'fixed_fields_only':True},indent=2)+'\n');print(json.dumps(runs))
