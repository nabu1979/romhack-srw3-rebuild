# SPDX-License-Identifier: MIT
"""Hash-bound local selector evidence; not a scenario decoder or game playthrough."""
from pathlib import Path
import argparse, hashlib, json, struct
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
class Image:
 def __init__(self,path):
  self.b=Path(path).read_bytes();self.sha256=hashlib.sha256(self.b).hexdigest()
  assert self.sha256==EXE_SHA, 'EXE revision mismatch'
  assert self.b[:8]==b'PS-X EXE'
  self.base,self.length=struct.unpack_from('<II',self.b,0x18)
  assert (self.base,self.length)==(0x80010000,1228800)
 def read(self,a,n):
  o=a-self.base+0x800
  assert 0x800<=o and 0<=n and o+n<=0x800+self.length
  return self.b[o:o+n]
 def u8(self,a):return self.read(a,1)[0]
 def u16(self,a):return int.from_bytes(self.read(a,2),'little')
 def u32(self,a):return int.from_bytes(self.read(a,4),'little')
SCE_SHA='7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
GATES={
 0x8011df18:0x800c2554, 0x80122cb0:0x800c2598, 0x800c256c:0x24632cb0,
 0x800c25a8:0x90420001, 0x800c25b0:0xa0620010, 0x800c25b8:0x24026002,
 0x8011dc20:0x80069e40, 0x80069e54:0x8ca5bf78, 0x80069e64:0x24a20004,
 0x80069e68:0xac620000, 0x80069e74:0x90a20003, 0x80069e78:0x90a30002,
 0x80069e7c:0x90a40001, 0x80069e80:0x00021600, 0x80069e84:0x00031c00,
 0x80069e8c:0x00042200, 0x80069e90:0x90a30000, 0x80069e9c:0x00a22821,
 0x80069ea4:0xac25bf78, 0x80069eac:0x3402f000,
 0x800ba248:0x24632b90, 0x800ba254:0x8c420000, 0x800ba25c:0x0040f809,
 0x8011dfa8:0x800c02a8, 0x8011df04:0x800ba230, 0x8011dfd4:0x800c1bc8,
 0x80122b98:0x800ba2dc, 0x80122bac:0x800ba330, 0x80122bb0:0x800ba33c,
 0x80122b6c:0x800b9f2c, 0x80122d20:0x800c2ff8,
 0x800b9f9c:0x24026005, 0x800c3044:0x24026001, 0x800ba330:0xaf8000f0,
 0x800ba338:0x24026001, 0x800ba2e8:0x90430012, 0x800ba2f0:0xac43649c,
 0x800ba2f8:0x24026001, 0x800c1be8:0x14820003, 0x800c1bf4:0x24026004,
 0x800c1c10:0x00a31821, 0x800c1c18:0xac23bf78,
 0x800c02bc:0x90c20001, 0x800c02c0:0x90c30000, 0x800c031c:0x104000b0,
 0x800c05ec:0x90420012, 0x800c05f0:0x306300ff, 0x800c05f8:0x00432825,
 0x800c061c:0x8c84bd40, 0x800c0620:0x0c01a5ef, 0x800c0624:0x30a500ff,
 0x800c062c:0xae026488, 0x800c03c0:0x24026002,
 0x800c04c8:0x24420002, 0x800c04cc:0xac820000, 0x800c04d4:0x8c426488,
 0x800c04e8:0xac22bf78, 0x800c04f0:0x3402f000,
 0x80069d30:0x90430000, 0x80069d34:0x24420001,
 0x80069d38:0xaf820288, 0x80069d3c:0xaf83028c,
 0x8013bd28:0x8019a218, 0x8013bd3c:0x8019b9c0,
}
# These local spans were inspected exhaustively, including called helpers.
SPANS={
 'c4_dispatch_and_setter':(0x800c2554,0x800c25bc),
 'long_relative_call':(0x80069e40,0x80069eb0),
 'bf_subdispatch':(0x800ba230,0x800ba274),
 'selector':(0x800c02a8,0x800c0664),
 'relative_resolver':(0x800697bc,0x800697f8),
 'range_clear':(0x800b9f2c,0x800b9fb8),
 'single_flag_clear':(0x800ba4e0,0x800ba528),
 'unit_reset':(0x800c2ff8,0x800c3050),
 'unit_records_reset':(0x800c71a0,0x800c7250),
 'zero_wrapper':(0x800b2270,0x800b2290),
 'zero_bytes':(0x80069824,0x80069848),
 'selector_copy':(0x800ba2dc,0x800ba2fc),
 'selector_compare':(0x800c1bc8,0x800c1c24),
}
def inspect(exe,scenario):
 im=Image(exe);sce=Path(scenario).read_bytes()
 assert hashlib.sha256(sce).hexdigest()==SCE_SHA
 for a,w in GATES.items():assert im.u32(a)==w,hex(a)
 # Only two targeted selector/call pairs, six bytes apiece.
 for a in (0x80016d60,0x80016ff5):assert im.read(a,6)==bytes.fromhex('e8 02 ff e8 fa ff')
 assert im.read(0x80016d56,2)==bytes.fromhex('bf 02')
 assert im.u8(0x80016d58)==0xf3
 assert im.u16(0x80016d59)==0x10 and im.u16(0x80016d5b)==74
 assert im.u8(0x80016d5d)==0xc4 and im.u16(0x80016d5e)==0
 # Local prefix starts at the actual long-call destination, not at neighboring table entry 8.
 assert im.u8(0x80010be4)==6
 long_target=(0x80010be5+im.u32(0x80010be5))&0xffffffff
 assert long_target==0x80016feb
 prefix=[(0x80016feb,0xd0,3,5),(0x80016ff1,0xc0,0,1),(0x80016ff3,0xbf,7,1)]
 for a,op,sub,argc in prefix:
  assert im.u8(a)==op and im.u8(a+1)==sub
 assert im.u16(0x80016fed)==224 and im.u16(0x80016fef)==255
 assert all(a+1+n==q for (a,_,_,n),(q,*_) in zip(prefix,prefix[1:]))
 assert prefix[-1][0]+2==0x80016ff5
 block=64;slot=block*8
 u=lambda p:struct.unpack_from('<I',sce,p)[0]
 start=slot+u(slot);entryslot=start+2*4;entry=entryslot+u(entryslot)
 assert start==0x98dd0 and entry==0x99c65 and sce[entry]==0xa1
 return {
  'exe_sha256':im.sha256,'scenario_sha256':SCE_SHA,
  'kind':'Static original-word and bounded-byte evidence; no gameplay reachability claim',
  'dispatch_separation':{'main_table':hex(0x8011dc08),'bf_main_slot':hex(0x8011df04),
    'bf_handler':hex(0x800ba230),'bf_subtable':hex(0x80122b90),
    'bf02_subslot':hex(0x80122b98),'bf07_subslot':hex(0x80122bac),
    'opcode06_main_slot':hex(0x8011dc20),'opcode06_handler':hex(0x80069e40),
    'opcode06_semantics':'Push argument pointer+4, add little-endian relative u32 to argument pointer, return F000'},
  'selector_handler':{'opcode':232,'address':hex(0x800c02a8),'table_base_global':hex(0x8013bd40),
    'selection': 'FF02 replaces high byte with current state+12, then resolves low byte 2 from loaded block',
    'selected_pointer_global':hex(0x80156488),'selection_return':hex(0x6002),
    'call_arg':hex(0xfffa),'call_saves_return':'VM argument pointer + 2',
    'call_sets_vm_pointer_at':hex(0x800c04e8),'call_return':hex(0xf000)},
  'first_pair':{'select_at':hex(0x80016d60),'call_at':hex(0x80016d63),
    'guard_start':hex(0x80016d56),'required_current_selector':74,
    'selector_64_branch_target':hex(0x80016d59+0x10),
    'selector_64_result':'Skips this pair',
    'equal_path_command':{'pc':hex(0x80016d5d),'opcode':0xc4,'subopcode':0,'parameter':0,
       'handler':hex(0x800c2598),'effect':'state+10=0; preserves state+12 and BD40; unconditional return6002'},
    'f3_semantics':'Compare [8015649C] with u16 at argument+2; unequal adds signed u16 at argument+0 to argument pointer and returns F000; equal returns6004'},
  'second_pair':{'local_subroutine_start':hex(long_target),'long_relative_callsite':hex(0x80010be4),
    'select_at':hex(0x80016ff5),'call_at':hex(0x80016ff8),'return_to':hex(0x80016ffb),
    'prefix_lengths':[{ 'pc':hex(a),'opcode':op,'subopcode':sub,'argument_bytes':n} for a,op,sub,n in prefix],
    'prefix_writes':[
      'D0/03 clears flags224..255, changing state+BC..BF only',
      'C0/00 resets [BD28] unit buffer length0x4A0, state halfwords+34,+36,+38, and state+10A length0x534',
      'BF/07 clears gp+F0 only'],
    'prefix_preserves':['current selector at state+12','loaded block pointer global BD40'],
    'precondition':'Control enters 16FEB with current selector64 and block64 already loaded into the buffer addressed by BD40'},
  'numeric_resolution':{'block':64,'entry_index':2,'block_file_offset':hex(start),
    'relative_slot_file_offset':hex(entryslot),'relative_delta':hex(u(entryslot)),
    'entry_file_offset':hex(entry),'first_opcode':sce[entry]},
  'word_gates':{hex(a):hex(w) for a,w in GATES.items()},
  'inspected_span_hashes':{n:{'start':hex(a),'end_exclusive':hex(z),'sha256':hashlib.sha256(im.read(a,z-a)).hexdigest()} for n,(a,z) in SPANS.items()},
  'limits':['Long-callsite 10BE4 is established, but reachability from common table entry3 startup is not proved',
    'Do not call neighboring builtin script entry8 an established caller',
    'No semantic story/stage title, victory/intermission label, or game-progress condition for selecting64 is established',
    'Buffer nonaliasing is checked against original EXE globals; arbitrary externally corrupted pointers are out of scope'],
 }
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exe');p.add_argument('scenario');p.add_argument('--output',required=True);a=p.parse_args()
 Path(a.output).write_text(json.dumps(inspect(a.exe,a.scenario),indent=2)+'\n')
 print('PASS: E8 FF02 / FFFA local selector evidence and prefix boundaries')
