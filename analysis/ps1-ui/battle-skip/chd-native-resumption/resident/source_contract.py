"""Read-only check of the exact approved BOOT; no game bytes written/exported."""
from pathlib import Path
import hashlib,struct
from d0_gate import need
BOOT_SHA256='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
WORDS={
 'vm_dispatch':(0x80069aec,(0x0040f809,0)),
 'player_sample':(0x8006b6b4,(0x3c028014,0x8c42bf78)),
 'enemy_sample':(0x8006a7a8,(0x02628025,0x32020020)),
 'd0_branch':(0x800b9efc,(0x10400005,0)),
 'vm_root':(0x80069850,(0x3c028001,0x8c420614)),
 'commit_table':(0x80122774,(0x800957a8,)),
}
def verify(path):
 b=Path(path).read_bytes();need(hashlib.sha256(b).hexdigest()==BOOT_SHA256,'Exact approved base BOOT')
 need(b[:8]==b'PS-X EXE','EXE signature');base=struct.unpack_from('<I',b,24)[0];need(base==0x80010000,'Original image base')
 def read(p,n):
  i=p-base+2048;need(i>=2048 and i+n<=len(b),'Bounded source read');return b[i:i+n]
 for name,(p,expected) in WORDS.items():need(struct.unpack('<'+'I'*len(expected),read(p,4*len(expected)))==expected,'Original hook preimage '+name)
 need(read(0x80011dca,4)==bytes.fromhex('52 00 00 10'),'Player prompt')
 need(read(0x80011d55,3)==bytes.fromhex('51 01 00'),'Enemy prompt')
 need(read(0x80011e4f,8)==bytes.fromhex('89 04 d0 02 01 00 f0 00'),'Original calculation immediately precedes D0')
 # zero return branches past operand advancement to original epilogue.
 need(struct.unpack('<I',read(0x80069af8,4))[0]==0x10600093,'Original return0 cooperative yield')
 return {'base_verified':True,'hook_preimages_verified':len(WORDS),'original_calculation_adjacent_to_d0':True,'return_zero_preserves_operand':True,'media_modified':False}
if __name__=='__main__':
 import sys,json
 print(json.dumps(verify(sys.argv[1])))
