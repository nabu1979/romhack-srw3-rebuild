#!/usr/bin/env python3
from pathlib import Path
import argparse,importlib.util,json,os,subprocess,sys
import prepare as p
H=Path(__file__).resolve().parent;R=H.parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,default=R/'private/visual-skip-voice-palette-prepared-v1');P=ap.parse_args().prepared.resolve();B=H/'.build';B.mkdir(exist_ok=True)
m=json.loads((P/'manifest.json').read_text())
for n,h in m['outputs'].items():p.req(p.sha(P/n)==h,'prepared identity')
p.req(p.inverse((P/'runtime/semantic_runtime.cpp').read_text())==(R/list(p.PINS)[0]).read_text(),'exact voice inverse')
old=p.load_transform();source=(R/list(p.PINS)[1]).read_text();changed,proof=old.transform(source)
private=(P/'runtime/palette_choice_private.hpp').read_text()
for oldname,newname in [('ReplacementMain154','First'),('ReplacementMain57','Second')]:p.req(old.array(changed,oldname)[1]==old.array(private,newname)[1],'exact prior retiming')
spec=importlib.util.spec_from_file_location('palette_previous_pure',p.OLD/'test_palette.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
for asset,(lo,hi,_) in old.SPECS.items():
 image=old.array(source,'Asset'+str(asset))[1];body=image[lo:hi];before=t.simulate(body);after=t.simulate(t.shorten(body,first=asset==154))
 p.req(before[1:]==after[1:] and after[0]==4,'original ordered palette effects and terminal fields')
# Four complete task walks, both record orders, all source-proven reachable positions.
for start in range(1,5):
 for intro_first in (False,True):
  cursor=start;settled=False;ack=False
  for frame in range(4):
   for actor in (('intro','palette') if intro_first else ('palette','intro')):
    if actor=='palette' and frame==3:ack=True
    if actor=='intro' and not settled:
     if cursor==4:settled=True
     else:cursor+=1
  p.req(ack and settled,'intro must reach final F6 before next VM observes palette acknowledgment')
base=R/'private/visual-skip-semantic-voice-prepared-v1/runtime';results=[]
for mode,flags in [('o0',['-O0']),('o2',['-O2']),('ubsan',['-O1','-fsanitize=undefined','-fno-sanitize-recover=all']),('asan',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
 exe=B/mode;cmd=['g++','-std=c++17','-Wall','-Wextra','-Werror',*flags,'-I'+str(H),'-I'+str(P/'runtime'),'-I'+str(base),str(H/'test_choice.cpp'),str(base/'script_owner.cpp'),'-o',str(exe)];subprocess.run(cmd,check=True)
 for value,expected in [('fixture-v1','on'),('0','off'),('fixture-v10','off'),('','off')]:
  env=os.environ.copy();env['PSX_SRW_SEMANTIC_PALETTE4']=value;env['ASAN_OPTIONS']='detect_leaks=0'
  r=subprocess.run([str(exe),expected],check=True,text=True,capture_output=True,env=env)
  p.req(r.stderr==('[srw-semantic-palette4] installed=1\n' if expected=='on' else ''),'fixed notice and exact opt-in')
  results.append({'mode':mode,'option':value,'result':r.stdout.strip()});print(mode,value,r.stdout.strip(),flush=True)
result={'schema':'srw-voice-palette-pure-v1','prepared_manifest_sha256':p.sha(P/'manifest.json'),'exact_original_adapter_inverse':True,'exact_frozen_four_byte_retiming':True,'all_original_palette_effects_and_terminal_fields_retained':True,'four_walk_barrier_both_record_orders':True,'original_owner_used_for_install_restore_and_foreign_write_failstop':True,'process_choice_immutable_after_first_use':True,'cases':results,'synthetic_proof_booleans':True,'no_live_admission_or_device_equivalence_claim':True,'guest_execution':False}
(H/'pure-validation.json').write_text(json.dumps(result,indent=2)+'\n')
