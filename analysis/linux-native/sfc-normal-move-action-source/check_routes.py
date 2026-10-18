#!/usr/bin/env python3
# Private authored source contract; no new license grant.
"""Evaluate original primary/subdispatch/returns for the finite ordinary move route."""
import hashlib,importlib.util,json,signal
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
# Original script PCs, not copied game payload. Context-specific logical selectors
# restrict only this experimental candidate; the original game remains unchanged.
NEW=[0x111eb,0x111ee,0x111f1,0x111f4,0x111f9,0x111fc,0x11201,0x11204,
 0x1122d,0x11230,0x11233,0x11235,0x11282,0x11285,0x11288,0x1128a,
 0x11815,0x11818,0x1181b,0x1181e,0x11821,0x11824,0x11828,0x1182c,0x1182f,0x11832,
 0x1183b,0x1183e,0x11841,0x11843,0x11846,0x11847,0x1184a,0x1184d,0x1184f,0x11852,
 0x11853,0x11861,0x11864,0x11867,
 0x119c0,0x119f2,0x119f5,0x119f7,0x11a15,0x11a7b,0x11a7d,0x11a7e,0x11a80,0x11a81,0x11a83,0x11a84,0x11a86,
 0x11a8c,0x11a8e,0x11a91,0x11a94,0x11a96,0x11a99,0x11aa2,0x11aa5,0x11aac,0x11aaf,0x11ab2,
 0x11ab5,0x11ab8,0x11abb,0x11abe,0x11ac0,0x11ac3,0x11ac6,0x11ac9,
 0x11aca,0x11acd,0x11ad0,0x11ad2,0x11ae4,0x11ae6,0x11aec,0x11af4,0x11afa,0x11afc,
 0x11b02,0x11b08,0x11b0a,0x11b0d,0x11b12,0x11b17,0x11b1a,0x11b1d,0x11b22,0x11b27,0x11b2a,0x11b2d,0x11b30]
RETURNS={0x11846:0x11204,0x11852:0x11204,0x11a7d:0x11a99,0x11a80:0x11a99,
 0x11a83:0x11a99,0x11a86:0x11a99,0x11ac9:0x111f4,0x11b30:0x11abe}
# Finite selectors accepted by the route. Other results still appear in the
# original-callee report and are not silently accepted as equivalent.
CHOICES={0x111f4:[0,1],0x11204:[0,2],0x119c0:[0],0x11a99:[0,1,2,3]}
def evaluate():
 boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 if hashlib.sha256(boot).hexdigest()!=BOOT_SHA:raise ValueError('BOOT source')
 model=load(ROOT/'public/sfc-normal-dispatch-contract-v3/source_model.py','model').Model(boot)
 rows=[]
 for relative in NEW:
  pc=0x80000000+relative;op=model.raw(pc,1)[0];handler=model.word(0x8011dc08+4*op)
  known={};follow=[]
  if relative in RETURNS:known.update({(0x8013bf98,4):1,(0x80150d08,4):0x80000000+RETURNS[relative]})
  if relative==0x11824:known[(0x8015c648,4)]=0x800994d0;follow=[0x800994d0]
  def deadline(*_):raise TimeoutError('source evaluation time bound')
  signal.signal(signal.SIGALRM,deadline);signal.alarm(10)
  try:
   variants=range(8) if relative==0x11ad2 else [None]
   evaluated=[]
   for value in variants:
    context=dict(known)
    if value is not None:context[(0x8013c048,1)]=value
    evaluated.append(model.evaluate(handler,pc,follow,context))
   r=evaluated[0]
   if len(evaluated)>1:
    for key in ('returns','operand_offsets','opaque_calls','direct_store_sites','unresolved','source_break_paths'):
     r[key]=sorted(set(x for result in evaluated for x in result[key]),key=str)
    r['terminals']=[term for result in evaluated for term in result['terminals']]
    r['unknown_return']=any(result['unknown_return'] for result in evaluated)
    r['input_bound']={'address':'0x8013c048','minimum':0,'maximum':7}
  finally:signal.alarm(0)
  if r['unknown_return'] or r['unresolved']:raise ValueError(hex(pc)+' unresolved '+str(r))
  cases=[]
  for terminal in r['terminals']:
   if not terminal['operand']:raise ValueError('unknown operand')
   for raw in terminal['raw']:
    value=int(raw,16)
    if relative in CHOICES and value not in [0x5000+2*x for x in CHOICES[relative]]:continue
    for post in terminal['operand']:
     post=int(post,16)
     if value==0:target=pc;mode='yield_same_command'
     elif value==0xf000:target=post;mode='fetch_immediate'
     elif value>>12==5:
      field=post+(value&4095);target=field+int.from_bytes(model.raw(field,2),'little',signed=True);mode='branch_immediate'
     elif value>>12 in (6,8,13):target=post+(value&4095);mode='fetch_immediate' if value>>12==6 else 'fetch_yield'
     else:raise ValueError('unhandled raw '+raw)
     cases.append({'raw':raw,'operand_delta':post-(pc+1),'next':hex(target),'main_mode':mode})
  cases=[dict(zip(('raw','operand_delta','next','main_mode'),x)) for x in sorted(set(tuple(c[k] for k in ('raw','operand_delta','next','main_mode')) for c in cases))]
  r.pop('terminals');rows.append({'script':hex(pc),'primary':hex(op),'handler':hex(handler),'cases':sorted(cases,key=lambda x:(x['raw'],x['operand_delta'],x['next'])),**r})
 return {'schema':'ordinary-move-source-returns-v1','guest_execution':False,'save_inputs':False,'new_nodes':len(rows),'nodes':rows}
if __name__=='__main__':print(json.dumps(evaluate(),indent=2))
