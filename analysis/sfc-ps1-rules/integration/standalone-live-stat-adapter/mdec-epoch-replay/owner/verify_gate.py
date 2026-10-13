#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify the finite owner host evidence and exact allowed source diff. No launch."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'phase78-owner-observer'
def need(ok,why):
 if not ok:raise ValueError(why)
def sha(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(name):return json.loads((HERE/name).read_text())
def main():
 old=(OLD/'owner_observer.lua').read_text();source=(HERE/'owner_observer.lua').read_text()
 changes=[
  ("need(s.mdec_uploads<2 and s.mdec_total<4,'mdec_table_count')","need(s.mdec_uploads<2,'mdec_table_count')"),
  ("need(s.mdec_epoch<2,'too_many_mdec_epochs');",''),
  ("  out('dma_admitted',{channel=ch,madr=madr,bcr=bcr,chcr=command,bytes_upper_bound=bytes,chain_nodes=nodes,pre_start=true})\n", "  out('dma_admitted',{channel=ch,madr=madr,bcr=bcr,chcr=command,bytes_upper_bound=bytes,chain_nodes=nodes,pre_start=true})\n  if ch==0 then out('mdec_table_uploaded',{mdec_epoch=s.mdec_epoch,mdec_uploads=s.mdec_uploads,mdec_total=s.mdec_total,madr=madr,bytes_upper_bound=128,pre_start=true}) end\n"),
  ("s.mdec_epoch=s.mdec_epoch+1;s.mdec_uploads=0;s.mdec_command=0\n", "s.mdec_epoch=s.mdec_epoch+1;s.mdec_uploads=0;s.mdec_command=0\n    out('mdec_epoch_started',{mdec_epoch=s.mdec_epoch,mdec_uploads=s.mdec_uploads,mdec_total=s.mdec_total,pc=at})\n")]
 for before,after in changes:
  need(old.count(before)==1,'Missing/duplicate allowed source fragment');old=old.replace(before,after)
 need(source==old,'Unexpected production source change')
 for name in ('owner_manifest.lua','owner_manifest.json','generate_manifest.py','run_host_tests.py','test_gpu_readback.lua'):
  need((HERE/name).read_bytes()==(OLD/name).read_bytes(),'Unchanged source differs: '+name)
 before="negative('mdec_third_reset_epoch',function(f)f:startup();for j=1,2 do mdecreset(f);upload(f,1);upload(f,2)end;mdecreset(f)end,'too_many_mdec_epochs')"
 after="positive('mdec_third_reset_epoch',function(f)f:startup();for j=1,3 do mdecreset(f);upload(f,1);upload(f,2)end;expect(f.handle.summary().mdec_epoch==3 and f.handle.summary().mdec_uploads==2 and f.handle.summary().mdec_total==6)end)"
 extension="expect(#cases==312,'phase78 case count changed')\ndofile(ROOT..'/test_mdec_epochs.lua')(new,test,negative,positive,expect,command,mdecreset,upload)\n"
 for name in ('test_owner_observer.lua','test_owner_observer_phase76.lua'):
  s=(HERE/name).read_text();need(s.count(after)==1,'Changed old test missing/duplicate');s=s.replace(after,before)
  if name=='test_owner_observer.lua':need(s.count(extension)==1,'Extension missing/duplicate');s=s.replace(extension,'')
  need(s==(OLD/name).read_text(),'Other prior test changed: '+name)
 for prefix,count in [('legacy',156),('host',373)]:
  normal=read(prefix+'-summary-normal.json');optimized=read(prefix+'-summary-optimized.json')
  need(normal==optimized and normal['status']=='PASS' and normal['cases']==count and len(normal['names'])==count and len(set(normal['names']))==count,'Host evidence/count differs')
  need((HERE/(prefix+'-tests-normal.log')).read_bytes()==(HERE/(prefix+'-tests-optimized.log')).read_bytes(),'normal/-O logs differ')
 prior=json.loads((OLD/'host-summary-normal.json').read_text());current=read('host-summary-normal.json')
 need(current['names'][:312]==prior['names'],'Previous 312 case identities/order changed')
 need(read('legacy-summary-normal.json')['names']==json.loads((OLD/'legacy-summary-normal.json').read_text())['names'],'Previous 156 case identities/order changed')
 inventory=read('phase78-preserved-before.json')
 for path,want in inventory.items():need(sha(path)==want,'Prior source/evidence changed: '+path)
 freeze=read('source-freeze.json')
 for name,row in freeze['artifacts'].items():
  p=HERE/name;need(sha(p)==row['sha256'] and p.stat().st_size==row['bytes'],'Frozen artifact changed: '+name)
 return {'schema':'phase82-owner-host-gate-v1','passed':True,'status':'HOST_PASS_NATIVE_NOT_RUN','host_cases':373,'prior_cases':312,'new_cases':61,'legacy_cases':156,'sole_prior_test_change':'third reset epoch negative becomes complete-three-epochs positive','normal_optimized_identical':True,'source_sha256':sha(HERE/'owner_observer.lua'),'manifest_lua_sha256':sha(HERE/'owner_manifest.lua'),'manifest_json_sha256':sha(HERE/'owner_manifest.json'),'production_scope_only_cumulative_caps_and_count_logs':True,'source_diff_exactly_verified':True,'manifest_and_payloads_unchanged':True,'old_source_and_evidence_unchanged':True,'prior_owner_files':len(inventory),'guest_instructions':0,'game_runs':0,'software_installs':0}
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
