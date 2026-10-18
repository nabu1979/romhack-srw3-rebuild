#!/usr/bin/env python3
"""Add four functional VM seam calls to a pinned rifle shard; never install/run."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
EXPECTED='519d50efb59552995e611c504b92cc91ea9c00e1ea6acb7211c96a3839e92d07'
INCLUDE='#include "SLPS_025.30_decls.h"\n'
DECL='\n/* Shared-Lifetime ordinary-card functional dispatch seams. */\nextern int srw_sfc_card_before(CPUState*);\nextern int srw_sfc_card_after(CPUState*);\n'
BEFORE='    { uint32_t _pgxa = cpu->gpr[28] + 652; cpu->gpr[2] = psx_cyc_load_word(cpu, cpu->gpr[28] + 652, 2, 0x10000000u);\n    PGXP_LOAD(0x8F82028Cu, _pgxa, cpu->gpr[2]); }  /* 0x80069AD4: 0x8F82028C */'
AFTER='    { uint32_t _pgx1 = cpu->gpr[2]; uint32_t _pgx2 = cpu->gpr[0]; cpu->gpr[3] = cpu->gpr[2];  /* move */\n    PGXP_ALU(0x00401821u, cpu->gpr[3], _pgx1, _pgx2); }  /* 0x80069AF4: 0x00401821 */'
PRE='    (void)srw_sfc_card_before(cpu);\n'
POST='    (void)srw_sfc_card_after(cpu);\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(v,why):
 if not v:raise ValueError(why)
def transform(raw):
 require(sha(raw)==EXPECTED,'Pinned rifle shard122 identity')
 original=raw.decode();require('srw_sfc_card_' not in original,'Already card-patched')
 require(original.count(INCLUDE)==1 and original.count(BEFORE)==2 and original.count(AFTER)==2,'Exact emitted seam coverage')
 result=original.replace(INCLUDE,INCLUDE+DECL).replace(BEFORE,PRE+BEFORE).replace(AFTER,POST+AFTER)
 restored=result.replace(DECL,'',1).replace(PRE,'').replace(POST,'')
 require(restored==original,'Exact reverse failed')
 # Instruction text, delay slots, slice/interrupt checks and original rifle
 # callbacks survive byte-for-byte. No source-generation regex rewrite.
 require(Counter(re.findall(r'\bsrw_sfc_rifle_\w+',result))==Counter(re.findall(r'\bsrw_sfc_rifle_\w+',original)),'Original rifle calls changed')
 require(result.count(PRE)==2 and result.count(POST)==2,'All overlapping entries required')
 report={'schema':'srw-card-seams-v1','input_sha256':sha(raw),'output_sha256':sha(result.encode()),'before_pc':'80069AD4','after_pc':'80069AF4','before_emitted_occurrences':2,'after_emitted_occurrences':2,'exact_reverse':True,'original_instruction_bytes_retained':True,'game_execution':False,'runtime_connected':False}
 return result.encode(),report

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input-shard',type=Path,required=True);p.add_argument('--output-dir',type=Path);a=p.parse_args()
 try:
  original=a.input_shard.read_bytes();proposed,report=transform(original)
  if a.output_dir:
   output=a.output_dir.resolve();private=(ROOT/'private').resolve()
   require(output!=private and private in output.parents,'Derived output must be a NEW private directory')
   require(not output.exists(),'Output already exists; preserve it')
   require(output.parent.is_dir(),'Existing output parent required')
   require(a.input_shard.resolve()!=output/'SLPS_025.30_full_122.c','Input/output collision')
   output.mkdir(mode=0o700)
   for name,data in [('SLPS_025.30_full_122.c',proposed),('manifest.json',(json.dumps(report,indent=2)+'\n').encode())]:
    with os.fdopen(os.open(output/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:f.write(data)
    require((output/name).read_bytes()==data,'Output readback')
  require(a.input_shard.read_bytes()==original,'Original changed')
  print(json.dumps(report,indent=2))
 except (ValueError,OSError,UnicodeError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
