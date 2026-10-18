#!/usr/bin/env python3
"""Pure source-bound/synthetic checks. No guest execution or emitted asset bytes."""
import hashlib,json
from pathlib import Path
from palette import shorten
import prepare_runtime as p
checks=0
def check(x,label):
 global checks;checks+=1
 if not x:raise AssertionError(label)
def refuses(fn):
 try:fn()
 except ValueError:return True
 return False

def simulate(body):
 # Original literal delay, EC, E0/E1 widths and F8 byte counter/relative rule.
 pc=delay=counter=0;trace=[];retired=False
 for frame in range(300):
  if delay:delay-=1;continue
  for step in range(1000):
   op=body[pc]
   if op<0xbf:delay=(op-1)&255;pc+=1;break
   if op==0xec:pc+=1
   elif op in (0xe0,0xe1):trace.append(bytes(body[pc:pc+7]));pc+=7
   elif op==0xf8:
    if not counter:counter=body[pc+1]
    counter=(counter-1)&255
    pc=pc+2+int.from_bytes(body[pc+2:pc+4],'little',signed=True) if counter else pc+4
   elif op==0xf5:
    check(body[pc+1]==0x9f,'only original authored signal31');trace.append(b'ack');pc+=2
   elif op==0xff:retired=True;return frame+1,trace,counter,delay
   else:raise ValueError('unsupported synthetic task opcode')
  else:raise ValueError('unbounded within-pass task')
 if not retired:raise ValueError('bounded task did not retire')

def synthetic(first):
 pairs,count=(2,16) if first else (4,8)
 body=bytearray([0xe0,17,34,51,68,85,102,0xec,2]);loop=len(body)
 for j in range(pairs):body.extend([0xe1,j+23,0,3,0,77,8])
 body.extend([0xec,1]);site=len(body);body.extend([0xf8,count]);body.extend((loop-(site+2)).to_bytes(2,'little',signed=True));body.append(0xff)
 return bytes(body)

def check_pair(body,first):
 saved=bytes(body);changed=shorten(body,first=first);a=simulate(body);b=simulate(changed)
 check(body==saved,'original input immutable');check(len(body)==len(changed),'same extent')
 check([i for i,(x,y) in enumerate(zip(body,changed)) if x!=y]==[8,24 if first else 38],'exact two sites')
 check(a[0]==(19 if first else 11) and b[0]==4,'source literal-delay pass counts')
 check(a[1:]==b[1:],'all semantic calls and final task counter/delay equal')
 check(sum(c[0]==0xe1 for c in b[1])==32,'all original 32 interpolation calls')
 # The existing assembler expands only final FF to ack+FF.
 a2=simulate(body[:-1]+bytes([0xf5,0x9f,0xff]));b2=simulate(changed[:-1]+bytes([0xf5,0x9f,0xff]))
 check(a2[1:]==b2[1:] and b2[1][-1]==b'ack','ack after all writes; later VM turn')
 for i in (8,24 if first else 38):
  for value in range(256):
   if value==body[i]:continue
   bad=bytearray(body);bad[i]=value;before=bytes(bad)
   check(refuses(lambda:shorten(bad,first=first)) and bytes(bad)==before,'invalid expected byte refuses unchanged')
 check(refuses(lambda:shorten(body[:-1],first=first)),'truncation refused')
 check(refuses(lambda:shorten(body+b'\xff',first=first)),'extension refused')
 bad=body[:-1]+b'\xec';check(refuses(lambda:shorten(bad,first=first)),'retirement mismatch refused')
 # Explicit counterexample: literal00 means 255 countdown, not no delay.
 zero=bytearray(body);zero[8]=0;check(simulate(zero)[0]>255,'zero literal wrap counterexample')

def main():
 for first in (True,False):check_pair(synthetic(first),first)
 # A successful F6/F7 signal0 branch cannot yield before its first
 # source7 write. On the later helper6 VM-clear boundary the only active
 # continuations are after source7/6/5/4, with literal01 already consumed.
 # The final false F7 -> C4/F9 -> F6 pass is modeled separately.
 for start in range(1,5):
  for intro_first in (False,True):
   cursor=start;settled=False;ack=False;last=[7,6,5,4][start-1]
   for frame in range(4):
    for actor in (('intro','palette') if intro_first else ('palette','intro')):
     if actor=='palette' and frame==3:ack=True
     if actor=='intro' and not settled:
      if cursor==4:settled=True
      else:last=[7,6,5,4][cursor];cursor+=1
   check(ack and settled and last==4,'four complete walks include terminal F6 before VM ack')
 # The inaccessible before-source7 continuation would require five passes
 # to reach F6. Preserve this counterexample rather than silently treating
 # the final source4 write as the terminal interpreter position.
 cursor=0;settled=False
 for _ in range(4):
  if cursor==4:settled=True
  else:cursor+=1
 check(not settled and cursor==4,'unreachable before-source7 counterexample')
 # RGB5 original recurrence: 32 calls preserve every endpoint from all scalar
 # source/destination combinations, even though intermediate uploads differ.
 for src in range(32):
  for dest in range(32):
   x=dest
   for _ in range(32):x+=int(x<src)-int(x>src)
   check(x==src,'finite RGB5 convergence')
 # Existing private source reconstruction tests bind the actual body and all
 # unchanged helper/voice/queue bytes without printing any original content.
 h=(p.BASE/'runtime/expected_asset_data.hpp').read_text();changed,proof=p.transform(h)
 for asset,(lo,hi,_) in p.SPECS.items():
  _,image=p.array(h,'Asset'+str(asset));check_pair(image[lo:hi],asset==154)
 check(sum(x['byte_edits'] for x in proof)==4,'total four replacement bytes')
 result={'schema':'srw-palette-pure-validation-v1','checks':checks,'passed':True,'source_bound_original_and_replacement':True,'original_semantic_call_sequences_equal':True,'original_passes':[19,11],'short_passes':[4,4],'new_guest_logging':False,'scope':'model of exact finite task bodies; not full CPU/device equivalence'}
 print(json.dumps(result));(Path(__file__).parent/'pure-validation.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
