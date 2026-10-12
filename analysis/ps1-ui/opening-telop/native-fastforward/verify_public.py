#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Public-only integrity and saved-summary validation; never runs a game."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def verify():
 m=json.loads((HERE/'publication_manifest.json').read_text());require(m['private_excluded'],'Private exclusion flag');seen=set()
 for e in m['files']:
  rel=Path(e['path']);require(not rel.is_absolute()and '..'not in rel.parts and rel.parts[0]not in('private','__pycache__'),'Unsafe public path');require(rel.suffix in('.py','.lua','.md','.json','.txt'),'Non-allowlisted extension');require(str(rel)not in seen,'Duplicate path');seen.add(str(rel));b=(HERE/rel).read_bytes();require(len(b)==e['bytes']and sha(b)==e['sha256'],'Public hash mismatch '+str(rel))
 checksums=json.loads((HERE/'SHA256SUMS.json').read_text());expected={e['path']:e['sha256']for e in m['files']};expected['publication_manifest.json']=sha((HERE/'publication_manifest.json').read_bytes());require(checksums==expected,'Checksum manifest mismatch')
 r=json.loads((HERE/'results/runtime-validation.json').read_text());require(r['successful_snapshot_runs']==5 and r['successful_cold_boot_runs']==1 and r['failed_process_trials']==2 and r['total_game_process_trials']==8,'Trial accounting');require(r['status']=='PASS WITH LIMITS'and all(r['checks'].values()),'Saved aggregate checks')
 require(r['native_bytes']==416 and r['code_changed_bytes']==323 and r['scenario_changed_bytes']==6,'Patch bounds')
 for name in ('natural','held','toggle','start','circle'):
  c=json.loads((HERE/f'results/{name}-v3.json').read_text());require(c['status']=='PASS WITH LIMITS'and all(c['checks'].values()),'Saved comparison '+name)
 cold=json.loads((HERE/'results/cold-boot-v1.json').read_text());require(cold['status']=='PASS WITH LIMITS'and all(cold['checks'].values()),'Saved cold boot');require(cold['startup_prefix_updates']==2 and cold['compared_resume_suffix_updates']==5495 and cold['logical_updates']==5497,'Cold prefix/suffix')
 return {'status':'PASS','files':len(seen),'runtime_reexecuted':False,'scope':'Allowlist file integrity and saved numerical consistency only'}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
