"""Face component for single final linker. No file writes or original bytes embedded."""
from pathlib import Path
import importlib.util,hashlib,struct
import face_bridge,face_adapter
p=Path(__file__).resolve().parents[1]/'image-resident-native/normalizer_clone.py'
s=importlib.util.spec_from_file_location('face_normalizer_clone',p);clone=importlib.util.module_from_spec(s);s.loader.exec_module(clone)
def emit(boot,pool):
 if hashlib.sha256(boot).hexdigest()!='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319':raise ValueError('approved BOOT')
 def source(lo,hi):return boot[lo-0x80010000+2048:hi-0x80010000+2048]
 ad=face_adapter.emit(pool);dummy=clone.emit(source(clone.START,clone.END),0x8020d000,{k:0x8020c000 for k in clone.POINTS});br=face_bridge.emit(0x8020c000,0x8021c100,ad['entries'],dummy['skips']);cl=clone.emit(source(clone.START,clone.END),0x8020d000,{k:br['entries'][k] for k in clone.POINTS})
 parts=[('face_bridge',0x8020c000,br['code']),('face_normalizer_private_clone',0x8020d000,cl['code']),('face_adapter',0x8020e000,ad['code'])]
 for i,(_,base,b) in enumerate(parts):
  if not(0x80200000<=base and base+len(b)<=0x80210000):raise ValueError('core bound')
  for _,other,c in parts[:i]:
   if not(base+len(b)<=other or other+len(c)<=base):raise ValueError('component overlap')
 patches=[];receipts=[]
 for pc,old,target in [(0x8009910c,0x8006eac8,br['entries']['load']),(0x80099084,0x8006eac8,br['entries']['draw']),*[(pc,clone.START,0x8020d000) for pc in (0x8006ed24,0x8006ee88,0x8006eec4)]]:
  w=struct.unpack('<I',source(pc,pc+4))[0]
  if w!=0x0c000000|((old>>2)&0x3ffffff):raise ValueError('call preimage')
  patches.append([pc,w,0x0c000000|((target>>2)&0x3ffffff)]);receipts.append(dict(address=pc,original_callee=old,new_callee=target,delay_slot_unchanged=True,delay_slot_sha256=hashlib.sha256(source(pc+4,pc+8)).hexdigest()))
 return dict(parts=parts,patches=patches,hook_receipts=receipts,init_call=ad['entries']['init'],zero_regions=[(0x8021c100,br['state_bytes'])],external_regions=[('face_adapter_state',0x8021c000,0x8021c010),('face_bridge_state',0x8021c100,0x8021c100+br['state_bytes'])],clone_inverse_equal=cl['inverse_equal'],clone_source_sha256=cl['source_sha256'],entries=br['entries'])
