# SPDX-License-Identifier: MIT
"""Read-only diagnosis of the repeated original display reset; no emulator run."""
import argparse,hashlib,json,os,struct
from pathlib import Path
from cache_contract import need,sha,ORIGINAL_SHA

GATES={
 0x8011DC3C:0x8006BC78,0x8011E074:0x8006BDB0,0x8011E0E4:0x8006D9F0,
 0x8006BCA4:0x0040F809,0x8006BDC4:0x0C01A51F,0x8006BDE0:0x3402D001,
 0x800694C0:0x0C04264C,0x800694C4:0x00002021,
 0x8010994C:0x0C0426FC,0x80109950:0x02002021,
 0x80109C20:0xAC620000,0x80109C54:0x0C042738,0x80109C64:0x0C042738,
 0x800687D8:0x0C04264C,0x8006DA00:0xAC435800,0x8006DA04:0x03E00008,
}

def inspect(exe,ram):
 need(sha(exe)==ORIGINAL_SHA and len(ram)==0x200000,'Pinned EXE and full stopped RAM')
 word=lambda a:struct.unpack_from('<I',exe,a-0x8000f800)[0]
 for a,w in GATES.items():need(word(a)==w,'Reset path source gate '+hex(a))
 rw=lambda a:struct.unpack_from('<I',ram,a&0x1fffff)[0]
 need(exe[0x80016C01-0x8000F800:0x80016C05-0x8000F800]==bytes([13,2,13,30]),'Original VM command pair')
 need(rw(0x8013BF78)==0x80016C02 and rw(0x8013BF7C)==13,'Stopped VM context')
 need(rw(0x801FFF10)==0x80109954 and rw(0x801FFF2C)==0x800694C8 and rw(0x801FFF64)==0x8006BDCC,'Captured saved-return chain')
 tables=[]
 for command,address in [(0x40000001,0x8012AB14),(0x60000000,0x8012AB98)]:
  b=exe[address-0x8000F800:address-0x8000F800+128]
  need(word(address-4)==command and b==ram[address&0x1fffff:(address&0x1fffff)+128],'Constant table unchanged')
  tables.append({'command':command,'source':address,'bytes':128,'sha256':sha(b),'stopped_ram_equals_original':True})
 return {'schema':'srw3-repeated-display-reset-v1','verdict':'Repeated original display initialization; the captured caller is not the separate movie-reset caller',
  'source_gates':len(GATES),'original_exe_sha256':sha(exe),'stopped_ram_sha256':sha(ram),
  'dispatch':{'opcode':13,'subopcode':2,'handler':0x8006BDB0,'display_initialization':0x8006947C,'mdec_reset':0x80109930,
              'observed_saved_caller_matches_display_init':True,'separate_movie_reset_caller':0x800687E0},
  'following_subopcode_30_only_clears_display_flag_and_returns':True,
  'constant_table_sources':tables,
  'minimal_unimplemented_alternative':'Replace the single-reset counter with a transaction state machine: prior pair complete, armed/pending absent and DMA0/1 idle; verified display-init caller; original reset; exact quant+scale table pair; idle. Dynamic decode and DMA1 remain rejected.',
  'limits':['The future transaction guard is proposed, not implemented or run.','This proves the captured reset path, not that every later reset or scene is safe.','No generalized MDEC decoder or emulator modification is proposed.'],
  'new_emulator_runs':0,'input_modified':False}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--ram',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 inputs=[a.exe.resolve(),a.ram.resolve()];before=[x.read_bytes()for x in inputs]
 out=a.output.resolve();root=Path(__file__).resolve().parent.parent
 need((out.is_relative_to(root/'public')or out.is_relative_to(root/'private'))and not os.path.lexists(a.output),'Fresh owned output')
 r=inspect(*before);need(all(p.read_bytes()==b for p,b in zip(inputs,before)),'Inputs unchanged')
 out.write_text(json.dumps(r,indent=2)+'\n');print('PASS: captured reset is original display reinitialization; no new run')
