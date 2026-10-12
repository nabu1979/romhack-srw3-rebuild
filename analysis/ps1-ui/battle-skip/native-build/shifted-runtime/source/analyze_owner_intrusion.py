# SPDX-License-Identifier: MIT
"""Read-only analysis of the reviewed first foreign-write stop; never runs a guest.

Reuses the established bounded decoder and raw-sector reader. Only hashes,
numeric ranges and acceptance facts are emitted, never decoded payload bytes.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
PINS = {
 'ui-frames/initial-inspection/public/inspect_frames.py':'f1fb0de8fc9cfa9b5c889ccc6872208694d6368722d398288f6a81b56ab369a3',
 'episode-title/load-options/public/check_resource_sizes.py':'a87cde4aba05be8eae69820a32f4b2307174271d625de5566ffc51510f2d3c33',
 'battle-skip/native-build/media/private/build-02/manifest.json':'42a26a707c332a5224f8d541dcaa146e36fbfe4c131e1e1496d33a1c2afd0d43',
 'private/inputs/disc/inventory.json':'a7d47b71c51b6292166d1e9525032aa6e743d2459bd5f34032e2d272ed718848',
}
def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok, why):
 if not ok: raise ValueError(why)
def load_module(name, rel):
 s=importlib.util.spec_from_file_location(name,ROOT/rel);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def analyze(run):
 for rel,digest in PINS.items(): need(sha((ROOT/rel).read_bytes())==digest,'Read-only source/input identity: '+rel)
 result=json.loads((run/'run.json').read_text());capture=json.loads((run/'owner-foreign-first.json').read_text());d=capture['detail'];g=d['registers'];dec=d['decoder']
 plan=json.loads((run/'launch-plan.json').read_text())
 need(result['launch_plan_sha256']=='fc83a0535e3966d6d31128c617b3158307dadeb802d640698181160eed26e5f1','Exact approved diagnostic')
 need(result['returncode']==4 and not result['passed'] and result['protected_inputs_unchanged'] and len(plan['protected_inputs'])==98,'Preserved failed-closed result and 98 pins')
 need(d['cause']=='Lua Breakpoint' and not d['writer_allowed'] and d['first_foreign_write'],'First forbidden CPU write')
 need((d['pc'],d['instruction'],d['width'],d['decoded_store']['effective_address'],d['decoded_store']['value'])==(0x8005476c,0xa0a20000,1,0x801f6004,0),'Expected pre-store diagnostic')
 ram=(run/'owner-foreign-first.ram').read_bytes();owner=(run/'owner-foreign-first.owner').read_bytes();initial=(run/'expected-initialized.bin').read_bytes()
 need(len(ram)==0x200000 and len(owner)==len(initial)==4096,'Capture sizes')
 need(owner==ram[0x1f6004:0x1f7004] and owner[:4032]==initial[:4032],'All immutable code and padding intact before attempted store')
 need(owner[0]==0xc0,'Proposed zero has not replaced first code byte')
 word=lambda a:struct.unpack_from('<I',ram,a&0x1fffff)[0]
 boot=(ROOT/'episode-title/native-title-cache-integration/private/build-01/boot.exe').read_bytes()
 spans={}
 for name,a,z in [('decoder',0x80054538,0x80054830),('sync_archive_reader',0x80058724,0x80058bc8),('sync_index_wrapper',0x80058fe8,0x80059164)]:
  observed=ram[a&0x1fffff:z&0x1fffff];original=boot[a-0x8000f800:z-0x8000f800]
  need(observed==original,'Unchanged original code '+name);spans[name]={'begin':a,'end_exclusive':z,'sha256':sha(original)}
 need(g['ra']==0x80058b94 and word(0x80058b8c)==0x0c01514e and word(g['sp']+0x8c)==0x80059148,'Exact archive/index call sites')
 a,b,at=dec['start_input']&0x1fffff,dec['start_output']&0x1fffff,dec['current_output']&0x1fffff
 need((a,b,at)==(0x1c01a3,0x1cb000,0x1f6004),'Current decoder globals/registers')
 decoder=load_module('established_frame_decoder','ui-frames/initial-inspection/public/inspect_frames.py')
 out,used=decoder.decompress(ram[a:b],max_input=b-a,max_output=0x200000-b)
 need((used,len(out))==(41337,176512),'Finite stream terminator and output length')
 need(out[:at-b]==ram[b:at] and out[at-b]==d['decoded_store']['value'],'Full produced prefix and next attempted byte match')
 stream=ram[a:a+used]
 reader=load_module('established_iso_reader','episode-title/load-options/public/check_resource_sizes.py')
 inventory=json.loads((ROOT/'private/inputs/disc/inventory.json').read_text());entry=next(x for x in inventory['iso_entries'] if x['path']=='Z_SMAP.BIN')
 manifest=json.loads((ROOT/'battle-skip/native-build/media/private/build-02/manifest.json').read_text())
 disc=ROOT/'battle-skip/native-build/media/private/build-02/srw3.bin'
 with disc.open('rb') as f: asset=reader.read_range(f,entry['lba'],entry['bytes'],0,entry['bytes'],disc.stat().st_size//2352)
 asset_sha=sha(asset)
 need(asset_sha==manifest['iso_inventory']['Z_SMAP.BIN']['sector_payload_2048_projection_sha256']==manifest['candidate_inventory']['Z_SMAP.BIN']['sector_payload_2048_projection_sha256'],'Base/candidate logical asset unchanged')
 need(asset.find(stream)==0x159a3 and asset.find(stream,0x159a4)==-1,'Unique full compressed stream')
 index=2;left,right=struct.unpack_from('<II',asset,index*8);left+=index*8;right+=index*8+4
 need((left,right)==(0x159a3,0x1fb1c) and asset[left:right]==stream,'Complete self-relative archive record 2')
 name_pointer=word(0x8011d138+16*4);name_at=name_pointer&0x1fffff
 need(g['s5']==16 and ram[name_at:name_at+12]==b'\\Z_SMAP.BIN\0','Retained reader file flags/table name identity')
 overlap=min(b+len(out),0x1f7004)-max(b,0x1f6004)
 need(overlap==380,'380-byte original decode overlap')
 differences=[{'offset':i,'initial':initial[i],'current':owner[i]} for i in range(4032,4096) if initial[i]!=owner[i]]
 need(differences==[{'offset':4044,'initial':1,'current':2}],'Only expected observed generation difference from post-init state')
 files=['launch-plan.json','run.json','owner-foreign-first.json','owner-foreign-first.ram','owner-foreign-first.owner','events.jsonl']
 inputs={name:sha((run/name).read_bytes()) for name in files}
 return {'schema':'native-square-first-owner-intrusion-analysis-v1','analysis_checks_passed':True,'placement_accepted':False,
  'reason':'Original Z_SMAP.BIN index 2 decompression overlaps immutable native code before first map',
  'run':{'returncode':4,'frame':capture['frame'],'cycles':capture['cycles'],'wall_seconds':result['wall_seconds'],'protected_input_count':98,'protected_inputs_unchanged':True,'writer_executed':False,'map_prompt_or_branches_reached':False},
  'store':{'pc':d['pc'],'effective_address':d['decoded_store']['effective_address'],'width':1,'proposed_value':0,'existing_value':owner[0]},
  'caller':{'decoder_return':g['ra'],'decoder_jal':0x80058b8c,'archive_return':word(g['sp']+0x8c),'indexed_reader_jal':0x80059140,'file_id':16},
  'stream':{'start':a|0x80000000,'end_exclusive':(a+used)|0x80000000,'bytes':used,'sha256':sha(stream),'input_bytes_consumed_at_stop':dec['input_consumed_before_store']},
  'output':{'begin':b|0x80000000,'end_exclusive':(b+len(out))|0x80000000,'bytes':len(out),'sha256':sha(out),'live_prefix_bytes_equal':at-b,'next_decoded_byte_matches_attempt':True,'full_length_is_offline_model_not_executed':True},
  'asset':{'name':'Z_SMAP.BIN','file_sha256':asset_sha,'unchanged_base_candidate':True,'record_index':2,'record_begin':left,'record_end_exclusive':right,'record_bytes':right-left,'full_stream_unique_match':True},
  'owner':{'begin':0x801f6004,'end_exclusive':0x801f7004,'overlap_begin':0x801f6004,'overlap_end_exclusive':0x801f6180,'overlap_bytes':overlap,'code_and_padding_4032_bytes_intact':True,'state_differences_from_initialization':differences},
  'alternative_arithmetic_only':{'begin':0x801f6180,'end_exclusive':0x801f7180,'bytes':4096,'decoder_half_open_adjacent':True,'gap_to_old_observed_sp':0x801f72f8-0x801f7180,'gap_to_old_map_memset':0x801f7308-0x801f7180,'accepted':False,'limitation':'Arithmetic only; sampled stack and one decoder do not establish new placement lifetime or nested stack safety'},
  'original_code_spans':spans,'input_hashes':inputs,'reused_source_pins':PINS,
  'limits':['No first-map or known-prompt completion','No native circle/square branches','No all-time main/IRQ/nested-stack high-water proof','No claim of whole-RAM equality','No new media or resumed offending writer']}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
 need(args.output.resolve().is_relative_to((ROOT/'battle-skip/native-build/runtime-prep/private').resolve()),'Private output scope')
 need(not args.output.exists(),'Fresh output required')
 report=analyze(args.run);args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'analysis_checks_passed':True,'placement_accepted':False,'overlap_bytes':380,'output_sha256':sha(args.output.read_bytes())}))
if __name__=='__main__':main()
