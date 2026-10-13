#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only exact-source host evidence verification. Launches no emulator."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'phase76-owner-observer'
ORIGINAL='d3c77996a1201f84e012fa25531c5f259dfd97af165b8bba6726a74f7df50eaf'
FINAL='fbf4ec7a99849ca7e17a015b3a25e2eb40731c4c23d2b44a316472899353b926'
def need(x,m):
 if not x:raise ValueError(m)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(n):return json.loads((HERE/n).read_text())
def main():
 need(sha(OLD/'owner_observer.lua')==ORIGINAL,'original module changed')
 need(sha(HERE/'owner_observer.lua')==FINAL,'final module changed')
 for name in ('owner_manifest.lua','owner_manifest.json','generate_manifest.py'):
  need((HERE/name).read_bytes()==(OLD/name).read_bytes(),'identity/generator changed '+name)
 original=(OLD/'test_owner_observer.lua').read_text()
 need((HERE/'test_owner_observer_phase76.lua').read_text()==original,'legacy test source changed')
 addition="expect(#cases==156,'original phase76 case count changed')\ndofile(ROOT..'/test_gpu_readback.lua')(new,test,negative,positive,expect)\n"
 new=(HERE/'test_owner_observer.lua').read_text();need(new.count(addition)==1,'extension hook missing/duplicate')
 need(new.replace(addition,'')==original,'original test cases edited')
 source=(HERE/'owner_observer.lua').read_text();start=source.index('   if command==0x01000200 then\n');end=source.index('   elseif command==0x01000401 then nodes=chain(madr)',start)
 restored=source[:start]+"   need(command~=0x01000200,'unsupported_gpu_to_ram')\n   if command==0x01000401 then nodes=chain(madr)"+source[end+len('   elseif command==0x01000401 then nodes=chain(madr)'):]
 restored=restored.replace("out('access',{access_kind=kind,","out('access',{kind=kind,")
 need(restored==(OLD/'owner_observer.lua').read_text(),'production edits outside allowed branch/diagnostic')
 for label,prefix in (('legacy','legacy'),('host','host')):
  need((HERE/(prefix+'-summary-normal.json')).read_bytes()==(HERE/(prefix+'-summary-optimized.json')).read_bytes(),label+' normal/O summary differs')
  need((HERE/(prefix+'-tests-normal.log')).read_bytes()==(HERE/(prefix+'-tests-optimized.log')).read_bytes(),label+' normal/O logs differ')
 old=read('legacy-summary-normal.json');new=read('host-summary-normal.json')
 need(old['status']=='PASS' and old['cases']==156,'legacy count/status')
 need(new['status']=='PASS' and new['cases']==312 and len(new['names'])==312,'extended count/status')
 need(new['names'][:156]==old['names'] and len(set(new['names']))==312,'legacy cases/order or duplicate names')
 need((HERE/'legacy-summary-normal.json').read_bytes()==(OLD/'host-test-summary-normal.json').read_bytes(),'legacy summary changed from original')
 need((HERE/'legacy-tests-normal.log').read_bytes()==(OLD/'host-tests.log').read_bytes(),'legacy log changed from original')
 m=read('owner_manifest.json');need(hashlib.sha256(bytes(m['owner_expected'])).hexdigest()==m['owner_sha256']=='b9dbab6c6ef50dfb4a435adf6dab1a6cae8b962596c9754691e0808b1e3f220c','owner bytes')
 need(hashlib.sha256(bytes(m['carrier_expected'])).hexdigest()==m['carrier_sha256']=='ee18de79ac6caa4668aacf2767d74ca9d60992484f58876ebd8d9c3be50a485b','carrier bytes')
 need(len(m['owner_expected'])==832 and len(m['carrier_expected'])==2048 and m['carrier_expected'][128:960]==m['owner_expected'],'owner/carrier length/content')
 before=read('protected-before.json');after=read('protected-after.json');need(before==after and len(before)==1411,'protected snapshot difference')
 for name,value in before.items():need(sha(name)==value,'protected material changed '+name)
 freeze=read('source-freeze.json')
 for name,entry in freeze['artifacts'].items():
  p=HERE/name;need(p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],'frozen artifact changed '+name)
 return {'schema':'phase78-owner-host-gate-v1','passed':True,'status':'HOST_PASS_NATIVE_FINAL_MODULE_NOT_RUN','host_cases':312,'original_cases_preserved':156,'new_cases':156,'normal_optimized_identical':True,'source_sha256':FINAL,'manifest_lua_sha256':sha(HERE/'owner_manifest.lua'),'manifest_json_sha256':sha(HERE/'owner_manifest.json'),'generator_unchanged':True,'manifest_and_payloads_unchanged':True,'production_scope_only_ch2_branch_and_access_kind':True,'protected_unchanged':True,'protected_files':len(before),'game_runs':0,'native_module_runs':0,'software_installs':0,'external_writes':0}
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
