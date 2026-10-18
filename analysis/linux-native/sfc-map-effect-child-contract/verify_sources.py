#!/usr/bin/env python3
# Private authored source review; no new license grant.
import hashlib, importlib.util, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def verify(root=ROOT, mutate=None):
 spec=importlib.util.spec_from_file_location('attack_sources',root/'public/sfc-normal-attack-selection-plan/verify_sources.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 boot=(root/'private/project/disc/SLPS_025.30').read_bytes();where,asset=module.read_map_effect(root/'private/decoded/SRW3_UI_20261013.bin')
 checks=0
 def need(ok,label):
  nonlocal checks
  checks+=1
  if not ok:raise ValueError(label)
 need(hashlib.sha256(boot).hexdigest()=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','BOOT identity')
 need(where==(232428,53889),'ISO extent')
 if mutate:asset=mutate(asset)
 need(hashlib.sha256(asset).hexdigest()=='77adaac8dac57fc89dd36d74dfbdb856a16b45acbc9f7dde3545402d281106b2','resource identity')
 pins=json.loads((HERE/'source-pins.json').read_text())
 for s in pins['boot_spans']:
  a,e=int(s['begin'],16),int(s['end_exclusive'],16);need(hashlib.sha256(boot[a-0x8000f800:e-0x8000f800]).hexdigest()==s['sha256'],'handler span')
 def word(a):
  need(0x8000f800<=a and a-0x8000f800+4<=len(boot),'BOOT bounds');return int.from_bytes(boot[a-0x8000f800:a-0x8000f800+4],'little')
 for op,handler in [(0xbf,0x80060208),(0xc0,0x80060224),(0xc3,0x80060270),(0xed,0x800613e4),(0xf0,0x800614a4),(0xf5,0x800618a4),(0xf6,0x800618f8),(0xfb,0x80065318),(0xff,0x80061c0c)]:need(word(0x8011cf5c+op*4)==handler,'renderer dispatch')
 for op,handler in [(0,0x80065354),(9,0x80066110),(10,0x80066544)]:need(word(0x8011daa0+op*4)==handler,'FB dispatch')
 need(word(0x8011d3a0+0xba*4)==0x80063e6c,'FA BA dispatch')
 need(word(0x80067664)==0x03e00008 and word(0x80067668)==0,'empty interpolation helper')
 # Traverse original task instructions; do not copy the source program out.
 roots=[];nodes=[];waiting=[];signals=[];delays=[]
 p=0x143c
 while p<=0x149b:
  op=asset[p];nodes.append(p)
  if op<0xbf:n=1;delays.append(op)
  elif op==0xfb:
   sub=asset[p+1];need(sub in (0,9),'root FB subset');n={0:3,9:4}[sub]
   if sub==9:need(asset[p+2]<5 and asset[p+3]==16,'bounded interpolation slot/count')
  elif op==0xf0:
   n=12;need(asset[p+1]&0x80,'relative child');roots.append(p+9+int.from_bytes(asset[p+9:p+11],'little',signed=True))
  elif op in (0xf5,0xf6):
   n=2;(signals if op==0xf5 else waiting).append((p,asset[p+1]))
  elif op==0xff:need(p==0x149b,'root terminator');break
  else:raise ValueError('unknown root operation')
  p+=n
 need(roots==[0x149c,0x14af,0x14c1,0x14d3,0x14e5],'five exact children')
 need(delays==[6]*4,'root stagger')
 need(waiting==[(0x1497,0x81)] and signals==[(0x143f,1),(0x1441,2),(0x1499,0x80)],'completion chain root')
 children=[]
 for index,start in enumerate(roots):
  p=start;seen=set();sig=[];wait=[];loops=[];delay=[]
  while p not in seen:
   need(start<=p<0x14f9,'child bounds');seen.add(p);op=asset[p]
   if op<0xbf:n=1;delay.append(op)
   elif op in (0xed,0xc3):n=1
   elif op in (0xbf,0xc0):n=2
   elif op==0xfa:need(asset[p+1]==0xba,'only renderer BA');n=4
   elif op in (0xf5,0xf6):n=2;(sig if op==0xf5 else wait).append(asset[p+1])
   elif op==0xfb:
    need(asset[p+1]==10 and asset[p+2]==index,'own interpolation slot');n=5
    target=p+3+int.from_bytes(asset[p+3:p+5],'little',signed=True);need(target==p-1 and asset[target]==1,'bounded counter loop back through one-tick delay');loops.append((p,target))
   elif op==0xff:break
   else:raise ValueError('unknown child operation')
   p+=n
  need(op==0xff,'child terminates after finite counter/waits')
  need(len(loops)==1,'one interpolation loop')
  need(sig==([0x81] if index==0 else [0x82] if index==4 else []),'child signal assignment')
  need(wait==([0x82] if index==0 else []),'child wait assignment')
  children.append({'start':hex(start),'end_inclusive':hex(p),'interpolation_steps':16,'post_wait_delay':30 if index==0 else 0})
 return {'schema':'map-effect-child-source-check-v1','checks':checks,'root_nodes':len(nodes),'children':children,'game_execution':False,'runtime_capture':False,'resource_written':False,'conditional_termination_only':True}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
