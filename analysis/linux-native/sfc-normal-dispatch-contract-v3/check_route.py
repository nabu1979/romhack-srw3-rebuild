#!/usr/bin/env python3
# Private authored offline source evaluation; no new license grant.
import hashlib,importlib.util,json,re,signal,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def module(path,name):
 sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
m=module(HERE/'source_model.py','source_model')
def check():
 p=ROOT/'public/sfc-normal-attack-token-v2';pins=json.loads((p/'artifact-manifest.json').read_text())
 for name,h in pins['files'].items():
  if hashlib.sha256((p/name).read_bytes()).hexdigest()!=h:raise ValueError('frozen v2 changed')
 boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 reader=module(ROOT/'public/sfc-normal-attack-selection-plan/verify_sources.py','asset_reader');_,asset=reader.read_map_effect(ROOT/'private/decoded/SRW3_UI_20261013.bin')
 model=m.Model(boot,asset);source=(p/'action_token.cpp').read_text()+(p/'attack_nodes.inc').read_text();results=[]
 for q in re.finditer(r'\{(0x[0-9a-f]+),(0x[0-9a-f]+|0),(0x[0-9a-f]+|0)(?:,Kind::(\w+))?\}',source):
  script=int(q[1],16);op=model.raw(script,1)[0];entry=model.word(0x8011dc08+op*4);follow=[];known={}
  if op==0x53:
   ctor={0x800117d2:(0x8015c648,0x800994d0),0x80011b35:(0x8015c654,0x8009a518),0x80011d16:(0x8015c668,0x8009b248)}[script]
   known[ctor[0],4]=ctor[1];follow=[ctor[1]]
  if q[4]=='ret':known.update({(0x8013bf98,4):1,(0x80150d08,4):int(q[2],16) if int(q[2],16) else 0x80011dca})
  if script==0x801c0030:known.update({(0x80156a6e,2):3,(0x8013c0e6,2):1,(0x8013bf98,4):0})
  row={'script':hex(script),'primary':hex(op),'handler':hex(entry),'kind':q[4] or 'fixed','v2_expected':q[3],'v2_next':q[2]}
  def deadline(signum,frame):raise TimeoutError('source-model time bound')
  signal.signal(signal.SIGALRM,deadline);signal.alarm(8)
  try:row.update(model.evaluate(entry,script,follow,known))
  except (ValueError,IndexError,TimeoutError) as e:row['model_error']=str(e)
  signal.alarm(0);results.append(row)
  print(len(results),hex(script),row.get("returns",[]),row.get("model_error",row.get("unresolved",[])),file=sys.stderr,flush=True)
 return {'schema':'ordinary-dispatch-source-model-v3','nodes':len(results),'guest_execution':False,'save_inputs':False,'runtime_logging':False,'results':results}
if __name__=='__main__':print(json.dumps(check(),indent=2))
