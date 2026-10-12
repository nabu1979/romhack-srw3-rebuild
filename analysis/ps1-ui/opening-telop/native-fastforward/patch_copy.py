# SPDX-License-Identifier: MIT
"""Create fresh private same-size copies. Exact input identities, never in-place."""
import argparse,json,os,struct
from pathlib import Path
from build_hook import generate,START,END,require,sha
from contract import EXE_SHA,SCE_SHA,PATCH,BEGIN,END as SCENE_END,redirect_copy,validate
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
def patch_bytes(exe,sce):
 validate(exe,sce)
 native,rows,labels=generate();require(len(native)==END-START,'Owned callback collision')
 require(0x80010000<=START<END<=0x8013be70,'Overlap with startup clear or unowned code')
 require(struct.unpack_from('<II',exe,0x18)==(0x80010000,len(exe)-0x800),'Load contract')
 candidate=bytearray(exe);candidate[START-0x8000f800:END-0x8000f800]=native
 scenario=bytearray(sce);scenario[BEGIN:SCENE_END]=redirect_copy(sce[BEGIN:SCENE_END])
 require(len(candidate)==len(exe)and len(scenario)==len(sce),'Input length changed')
 require(all(START-0x8000f800<=i<END-0x8000f800 for i,(x,y)in enumerate(zip(exe,candidate))if x!=y),'Code outside placement')
 require([i for i,(x,y)in enumerate(zip(sce,scenario))if x!=y]==[p[0]for p in PATCH],'Scenario diff boundary')
 return bytes(candidate),bytes(scenario),{'code_start':START,'code_end':END,'code_file_start':START-0x8000f800,'code_file_end':END-0x8000f800,'native_bytes':len(native),'native_sha256':sha(native),'labels':labels,'code_changed_bytes':sum(a!=b for a,b in zip(exe,candidate)),'scenario_changed_offsets':[p[0]for p in PATCH]}
def run(label):
 require(label and all(c.isalnum()or c in '-_' for c in label),'Unsafe label')
 dst=HERE/'private'/label;require(not os.path.lexists(dst),'Fresh output required')
 exe=ROOT/'private/inputs/ps1-extracted/boot.exe';sce=ROOT/'private/inputs/ps1-extracted/3_SCE.BIN'
 before={str(p):sha(p.read_bytes())for p in (exe,sce)}
 e,s,report=patch_bytes(exe.read_bytes(),sce.read_bytes());dst.mkdir()
 (dst/'boot.exe').write_bytes(e);(dst/'3_SCE.BIN').write_bytes(s)
 after={str(p):sha(p.read_bytes())for p in (exe,sce)};require(before==after,'Original input changed')
 report.update({'status':'candidate copy only; runtime acceptance separate','inputs_unchanged':before==after,'input_sha256':{'exe':EXE_SHA,'sce':SCE_SHA},'output_sha256':{'boot.exe':sha(e),'3_SCE.BIN':sha(s)}})
 (dst/'copy-manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();run(a.label)
