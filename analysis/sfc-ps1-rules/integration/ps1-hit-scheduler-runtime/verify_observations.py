# SPDX-License-Identifier: MIT
"""Independent state-machine replay from actual OpenBIOS random returns.
Does not replace, predict, stub, or modify the BIOS random function.
"""
import argparse,hashlib,json,collections
from pathlib import Path
class RandomTape:
 def __init__(self,values):self.values=values;self.pos=0
 def draw(self):
  if self.pos>=len(self.values):raise AssertionError('Model requested an unobserved random return')
  value=self.values[self.pos];self.pos+=1;return value
 def scaled(self,n):return ((((self.draw()-1)*n)&0xffffffff)//0x7fff)+1

def transition(before,army,rate,tape):
 state=list(before);hit=0
 if 6<=rate<=95:
  bucket=(rate-6)//10;base=army*99+bucket*11
  outcome=state[base+state[base]+1]
  if outcome:
   if outcome==1:hit=1
   else:
    state[base:base+11]=[0,2]+[0]*9
    hit=int(tape.scaled(100)+rate>100)
    for _ in range(bucket+(not hit)):
     while True:
      index=tape.scaled(9)&255
      if state[base+1+index]!=1:break
     state[base+1+index]=1
    for _ in range(3):
     while True:
      index=tape.scaled(9)&255
      if state[base+1+index]!=2:break
     state[base+1+index]=2
  state[base]=(state[base]+1)&255
 else:
  hit=int(rate!=0 and (rate==100 or tape.scaled(100)+rate>100))
 return hit,state

def verify(path):
 source=Path(path);observed=json.loads(source.read_text());rows=[];initial=[0,2]+[0]*9;previous=initial*36
 guard=[0x5a,0xa5,0x5a,0xa5]*4;counts=collections.Counter();rand_count=0;no_random_history_calls=0
 for row in observed['calls']:
  before=row['before_with_guards'];after=row['after_with_guards'];army=row['army'];rate=row['rate'];tape=RandomTape(row['random_returns'])
  expected,state=transition(before[16:-16],army,rate,tape)
  match=state==after[16:-16] and expected==row['observed']
  replay_consumed_all=tape.pos==len(tape.values)
  guards=before[:16]==guard and before[-16:]==guard and after[:16]==guard and after[-16:]==guard
  continuity=previous==before[16:-16];previous=after[16:-16]
  changed=[i for i,(a,b) in enumerate(zip(before[16:-16],after[16:-16])) if a!=b]
  chosen=set(range(army*99+((rate-6)//10)*11,army*99+((rate-6)//10+1)*11)) if 6<=rate<=95 else set()
  isolated=all(i in chosen for i in changed)
  passed=match and replay_consumed_all and guards and continuity and isolated
  if 6<=rate<=95 and not tape.values:no_random_history_calls+=1
  rand_count+=len(tape.values);counts[(army,rate)]+=1
  rows.append({'index':row['index'],'army':army,'rate':rate,'observed':row['observed'],'expected':expected,'random_calls':len(tape.values),'changed_matrix_byte_offsets':changed,'model_state_equal':state==after[16:-16],'all_random_returns_consumed':replay_consumed_all,'matrix_continuity':continuity,'other_armies_and_buckets_unchanged':isolated,'guard_bytes_unchanged':guards,'pass':passed})
 return {'scope':'Original MIPS scheduler/init + unmodified OpenBIOS rand, synthetic army/rate inputs and initialized state; not whole-game combat',
  'observed_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'cases':len(rows),'passed':sum(r['pass'] for r in rows),'all_pass':all(r['pass'] for r in rows),
  'random_return_count':rand_count,'history_range_calls_without_random':no_random_history_calls,
  'groups':[{'army':a,'rate':r,'calls':n} for (a,r),n in sorted(counts.items())],
  'rows':rows,
  'limits':['One fixed BIOS srand seed (1); no empirical probability distribution claim','Only specified rates/armies and state sequences','No retail BIOS comparison, original retail entry, full battle, or SFC behavior equivalence claim']}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('observed');p.add_argument('--output');a=p.parse_args();r=verify(a.observed);text=json.dumps(r,indent=2)+'\n'
 if a.output:Path(a.output).write_text(text)
 print(json.dumps({k:v for k,v in r.items() if k not in ['rows','groups','limits']},indent=2))
 if not r['all_pass']:raise SystemExit(1)
