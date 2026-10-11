# SPDX-License-Identifier: MIT
"""Hash-bound local loader and archive range evidence. Does not perform disc I/O."""
import argparse,hashlib,json,struct
from pathlib import Path
from effective_address import lui_memory_address
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA='7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
# Sparse instruction gates, not a whole function or table dump.
GATES={
 0x800dfa9c:0x3c048016, 0x800dfaa0:0x3c038014, 0x800dfaa4:0x8c63bd3c, 0x800dfaac:0x8c63001c, 0x800b21a8:0x3c078014,
 0x800ba248:0x24632b90,0x800ba244:0x90420000,0x800ba25c:0x0040f809,
 0x800ba280:0x90620012,0x800ba288:0xa0620013,0x800ba29c:0x90420001,0x800ba2a4:0xa0620012,
 0x800ba2b4:0x8c42bd3c,0x800ba2c0:0x90440012,0x800ba2c4:0x0c02c866,
 0x800b21a0:0x308600ff,0x800b21a4:0x2404000e,0x800b21ac:0x8ce7bd40,0x800b21b0:0x2405ffff,
 0x800b21b8:0x0c0163fa,0x800b21bc:0xafa20010,
 0x80058ff4:0x24090003,0x80059000:0x30822000,0x8005902c:0x14620049,
 0x80059038:0x2442d0b8,0x80059044:0x8c680000,0x80059050:0x01261004,
 0x8005906c:0x30828000,0x80059070:0x10400014,
 0x80059114:0x24e3fffc,0x80059118:0x00431823,0x80059124:0x01263004,0x80059128:0x00e63021,
 0x80059138:0xafa30010,0x8005913c:0xafac0014,0x80059140:0x0c0161c9,
 0x80059344:0x3083ffff,0x80059348:0x3c028012,0x8005934c:0x2442d138,0x80059350:0x00031880,0x80059358:0x8c620000,
 0x800dfaa8:0x3c02800d,0x800dfab0:0x244245c4,0x800dfab4:0xac82bd40,
}
def inspect(exe,scenario):
 x=Path(exe).read_bytes();b=Path(scenario).read_bytes()
 assert hashlib.sha256(x).hexdigest()==EXE_SHA and hashlib.sha256(b).hexdigest()==SCE_SHA,'Revision mismatch'
 def read(a,n):return x[a-0x8000f800:a-0x8000f800+n]
 def u(a):return struct.unpack('<I',read(a,4))[0]
 for a,w in GATES.items():assert u(a)==w,hex(a)
 pointers={0x8011df04:0x800ba230,0x80122b90:0x800ba274,0x80122b94:0x800ba2b0,0x8011d170:0x80010200,0x8013bd40:0x8019141c}
 for a,v in pointers.items():assert u(a)==v,hex(a)
 filename=read(u(0x8011d138+14*4),64).split(b'\0',1)[0].decode('ascii');assert filename=='\\THIRD\\3_SCE.BIN'
 audits=[]
 for start,end,expected in [(0x800dfa9c,0x800dfab4,0x8015bd40),(0x800b21a8,0x800b21ac,0x8013bd40),(0x800ba2b0,0x800ba2b4,0x8013bd3c)]:
  actual=lui_memory_address([u(a) for a in range(start,end+4,4)]);assert actual==expected
  audits.append(dict(start=hex(start),end=hex(end),effective_address=hex(actual)))
 n=64;slot=8*n;s,e=struct.unpack_from('<II',b,slot);start=slot+s;end=slot+4+e;length=e-(s-4)
 assert (start,end,length)==(0x98dd0,0x9bf48,0x3178)
 entry=start+8+struct.unpack_from('<I',b,start+8)[0];assert entry==0x99c65
 flag=entry+52;assert b[flag:flag+4]==bytes([0xd0,0,68,0])
 return dict(exe_sha256=EXE_SHA,scenario_sha256=SCE_SHA,instruction_gates=len(GATES),instruction_addresses=[hex(a) for a in GATES],pointer_gates={hex(a):hex(v) for a,v in pointers.items()},
  selector=dict(field='u8([8013BD3C]+0x12)',setter='BF/00 -> 800BA274; old value copied to +0x13',loader='BF/01 -> 800BA2B0 -> 800B2198',input=64),
  file=dict(index=14,table='0x8011d138',slot='0x8011d170',string_address='0x80010200',path=filename,filename_consumer='0x8005931c'),
  archive=dict(block_index=n,slot=hex(slot),start=hex(start),end_exclusive=hex(end),length=length,formula='slot=8*index; start=slot+u32(slot); end=slot+4+u32(slot+4)',entry_index=2,entry=hex(entry),entry_relative=hex(entry-start),flag68_offset=hex(flag),flag68_distance_from_entry=52),
  destination=dict(pointer='0x8013bd40',initial_data_value='0x8019141c',evidence='word stored in original EXE data; later writes/lifetime not exhaustive'),
  address_audit=audits,
  correction=dict(retracted='800DFAB4 initializes 8013BD40 to 800D45C4',actual_store_target='0x8015bd40',reason='LUI a0,8016 plus signed BD40; different pointer slot',unaffected='indexed archive ranges, loader read at B21AC, and artificial-buffer E8 observations'),
  preconditions=['Generic loader requires I/O state [80150D50]==2','Indexed header pointer [8011D0B8+4*14] must be initialized; initial EXE value is FFFFFFFF','The selected archive data must have been loaded into [8013BD40] before E8/FF02; E8 does not load the file'],
  limits=['Static loader/I/O connection only, not a completed CD read','state+12 is called a selector; no story-number or stage-name assertion','No total archive block-count assertion','No full search for all writes of selector64'])
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('scenario');a=p.parse_args();print(json.dumps(inspect(a.exe,a.scenario),indent=2))
