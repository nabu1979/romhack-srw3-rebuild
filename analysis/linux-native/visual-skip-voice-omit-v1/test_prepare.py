#!/usr/bin/env python3
from pathlib import Path
import argparse,json,re,subprocess,os
import prepare
H=Path(__file__).resolve().parent;R=H.parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,default=R/'private/visual-skip-voice-omit-prepared-v2');P=ap.parse_args().prepared.resolve();B=H/'.build';B.mkdir(exist_ok=True)
m=json.loads((P/'manifest.json').read_text())
for n,h in m['outputs'].items():prepare.req(prepare.sha(P/n)==h,'prepared identity')
prepare.req(prepare.strip((P/'runtime/semantic_runtime.cpp').read_text())==(R/list(prepare.PINS)[0]).read_text(),'adapter inverse')
prepare.req(prepare.strip((P/'game/SLPS_025.30_full_158.c').read_text().replace(prepare.NEW,prepare.OLD))==(R/list(prepare.PINS)[1]).read_text(),'shard inverse')
prepared_shard=(P/'game/SLPS_025.30_full_158.c').read_text()
seams=re.findall(r'    /\* SRW_VOICE_OMIT_EDGE_BEGIN \*/.*?    /\* SRW_VOICE_OMIT_EDGE_END \*/',prepared_shard,flags=re.S)
prepare.req(seams==[prepare.NEW],'one exact prepared seam')
(B/'seam_under_test.inc').write_text(seams[0])
results=[]
for mode,flags in [('o0',['-O0']),('o2',['-O2']),('ndebug',['-O2','-DNDEBUG']),('ubsan',['-O1','-fsanitize=undefined','-fno-sanitize-recover=all']),('asan',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
 exe=B/mode;cmd=['g++','-std=c++17','-Wall','-Wextra','-Werror','-Wpedantic',*flags,'-I'+str(H),'-I'+str(B),str(H/'test_gate.cpp'),'-o',str(exe)];subprocess.run(cmd,check=True)
 env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';r=subprocess.run([str(exe)],capture_output=True,text=True,env=env,check=True)
 prepare.req(r.stderr=='[srw-semantic-voice-omit] omitted=1\n','one fixed report');print(mode,r.stdout.strip());results.append({'mode':mode,'result':r.stdout.strip()})
r={'schema':'srw-voice-omit-pure-v1','tests':results,'exact_source_inverse':True,'actual_authored_gate_and_actual_prepared_edge_tested':True,'owner_health_stubbed':True,'full_admission_not_proved_by_synthetic_fixture':True,'guest_execution':False,'prepared_manifest_sha256':prepare.sha(P/'manifest.json')}
(H/'pure-validation.json').write_text(json.dumps(r,indent=2)+'\n')
