#!/usr/bin/env python3
# Private authored source checks; no new license grant.
import hashlib,json
from pathlib import Path
from check_routes import evaluate,load,ROOT,HERE,BOOT_SHA

def verify(report=None):
 boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes();checks=0
 def need(ok,why):
  nonlocal checks
  checks+=1
  if not ok:raise ValueError(why)
 need(hashlib.sha256(boot).hexdigest()==BOOT_SHA,'BOOT pin')
 pins=json.loads((HERE/'source-pins.json').read_text())
 for name,digest in pins['files'].items():
  path=ROOT/name;need(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'dependency pin '+name)
  if name.endswith('/artifact-manifest.json'):
   for file,h in json.loads(path.read_text())['files'].items():need(hashlib.sha256((path.parent/file).read_bytes()).hexdigest()==h,'frozen dependency '+file)
 for span in pins['source_spans']:
  first=int(span['begin'],16)-0x8000f800;last=int(span['end_exclusive'],16)-0x8000f800
  need(hashlib.sha256(boot[first:last]).hexdigest()==span['sha256'],'source span '+span['name'])
 def data(a,n):
  need(0x8000f800<=a and a+n-0x8000f800<=len(boot),'source bounds')
  return boot[a-0x8000f800:a-0x8000f800+n]
 def word(a):return int.from_bytes(data(a,4),'little')
 def ins(a,op,rs,rt,imm):
  w=word(a);need((w>>26,w>>21&31,w>>16&31,w&65535)==(op,rs,rt,imm&65535),'instruction fields '+hex(a))
 def jump(a,target):
  w=word(a);need(w>>26==3 and 0x80000000|((w&0x3ffffff)<<2)==target,'original call '+hex(a))
 def branch(a,target):
  w=word(a);d=w&65535;d=d if d<32768 else d-65536
  need(w>>26 in (1,4,5,6,7) and a+4+4*d==target,'original branch '+hex(a))
 entries=[0x8ff44,0x9082c,0x91eec,0x91f68,0x925b8,0x92638,0x92bb4,0x93038,0x93100,0x93444,0x93498]
 need(word(0x8011dc08+0x88*4)==0x8008ff00,'primary move dispatcher')
 for i,a in enumerate(entries):need(word(0x80122718+4*i)==0x80000000+a,'move subdispatcher')
 # Exact original-coordinate stores, destination writers and path binding.
 for args in [(0x800900f8,36,3,9,0),(0x80090108,40,1,9,-16476),(0x80090134,40,1,8,-16475),
  (0x80091f2c,40,1,3,-16495),(0x80091f34,40,1,4,-16496),
  (0x80092620,43,28,16,528),(0x80092698,40,2,3,0),
  (0x80092728,40,3,4,1),(0x8009274c,40,2,4,0),(0x80092930,40,2,5,0),
  (0x80092960,36,2,4,0),(0x80092988,41,3,2,24),(0x800929b8,41,3,2,24),
  (0x80092a64,40,28,3,532),(0x80092ac4,40,28,3,532),
  (0x80092b24,40,28,3,533),(0x80092b84,40,28,3,533),
  (0x80092b94,9,3,3,1),(0x80092b98,43,28,3,528),
  (0x80092fb0,33,3,2,24),(0x80092fc0,33,3,2,28),
  (0x80092fe0,36,28,4,532),(0x80092ff8,40,3,2,0),
  (0x8009300c,36,28,5,533),(0x80093024,40,4,3,1),
  (0x80093168,10,2,2,1000),(0x80093178,41,3,2,24),(0x800931ac,41,3,2,24),
  (0x800931b0,9,0,4,999),(0x800931b4,41,3,4,24),(0x800931d8,41,2,4,24),
  (0x80093220,15,0,3,0x400),(0x80093228,43,5,2,0),
  (0x8009339c,40,2,3,0),(0x800933b8,36,4,4,-16475),(0x800933c4,40,2,4,1),
  (0x800933dc,36,4,4,-16476),(0x800933e8,40,2,4,0),(0x80093420,40,2,6,0)]:ins(*args)
 need(word(0x80093224)&63==37,'cancel exact OR, not ignored flag')
 branch(0x8009277c,0x800928fc);branch(0x80093230,0x80093380)
 jump(0x80092614,0x800813b8);jump(0x8009342c,0x800799e0)
 # Directional delta precedence is original 8:+X,4:-X,2:+Y,1:-Y.
 # The finite implementation accepts one-hot directions only.
 for a,v in [(0x80092a1c,8),(0x80092a7c,4),(0x80092adc,2),(0x80092b3c,1)]:ins(a,12,2,2,v)
 for a,v in [(0x80092a60,1),(0x80092ac0,-1),(0x80092b20,1),(0x80092b80,-1)]:ins(a,9,0,3,v)
 for a,v in [(0x800929bc,0x5001),(0x80092b90,0x5003),(0x8009301c,0x6001),(0x80093438,0x6001)]:ins(a,9,0,2,v)
 # Cancellation's last helper writes renderer records only, no nested calls.
 need(not any(word(a)>>26==3 for a in range(0x800799e0,0x80079b3c,4)),'renderer helper has no calls')
 stores=[a for a in range(0x800799e0,0x80079b3c,4) if word(a)>>26 in (40,41,43)]
 need(stores==[0x80079a04,0x80079a0c,0x80079a48,0x80079a78,0x80079a98,0x80079acc,0x80079ae4,0x80079afc,0x80079b14,0x80079b2c],'renderer helper store closure')
 ins(0x800799e4,15,0,3,0x8017);ins(0x800799e8,13,3,3,0x23f8)
 ins(0x800799ec,15,0,2,0x8017);ins(0x800799f0,13,2,2,0x1f58)
 # Main continuation is evaluated from the actual original MIPS too.
 report=evaluate() if report is None else report
 model=load(ROOT/'public/sfc-normal-dispatch-contract-v3/source_model.py','main_model').Model(boot)
 count=0
 for row in report['nodes']:
  pc=int(row['script'],16)
  for c in row['cases']:
   raw=int(c['raw'],16);post=pc+1+c['operand_delta'];nxt=int(c['next'],16)
   if raw==0:need(nxt==pc and post==pc+1,'raw-zero command and operand preservation')
   r=model.evaluate(0x80069af4,pc,known={(0x8013bf78,4):post},entry_regs={2:raw,16:0x80010490,17:0x8011dc08},stops=(0x80069ad4,0x80069d48))
   need(not r['unresolved'] and not r['opaque_calls'] and not r['source_break_paths'],'main evaluated continuation')
   stop=0x80069d48 if raw==0 or raw>>12 in (8,13) else 0x80069ad4
   operand=post if raw==0 else nxt+1;opcode=data(pc if raw==0 else nxt,1)[0]
   facts={(x['stop'],tuple(x['operand'] or()),tuple(x['opcode'] or())) for x in r['terminals']}
   need(facts=={(hex(stop),(hex(operand),),(opcode,))},'callee/main operand agreement '+hex(pc));count+=1
 return {'schema':'ordinary-move-source-verified-v1','checks':checks,'new_nodes':len(report['nodes']),'main_cases':count,'guest_execution':False,'save_inputs':False,'opaque_helpers_proven':False,'native_ready':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
