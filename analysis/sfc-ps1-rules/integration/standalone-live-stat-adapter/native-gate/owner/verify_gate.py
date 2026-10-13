#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only frozen component/evidence gate. Never launches any emulator/game."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def need(ok,why):
 if not ok:raise ValueError(why)
def sha(data):return hashlib.sha256(data).hexdigest()
def read(name):return json.loads((HERE/name).read_text())
def verify():
 freeze=read('source-freeze.json')
 for name,entry in freeze['artifacts'].items():
  b=(HERE/name).read_bytes();need(len(b)==entry['bytes'] and sha(b)==entry['sha256'],'changed frozen artifact '+name)
 host=read('host-test-summary.json');need(host['status']=='PASS' and host['cases']==156,'host cases')
 need((HERE/'host-test-summary.json').read_bytes()==(HERE/'host-test-summary-normal.json').read_bytes(),'normal optimized host mismatch')
 need((HERE/'host-tests.log').read_bytes()==(HERE/'host-tests-optimized.log').read_bytes(),'normal optimized host logs mismatch')
 api=read('api-fixtures/acceptance-manifest.json');need(api['all_passed'] and api['native_cases']==6,'native api fixtures')
 for name,entry in api['artifacts'].items():
  b=(HERE/'api-fixtures'/name).read_bytes();need(len(b)==entry['bytes'] and sha(b)==entry['sha256'],'changed api evidence '+name)
 native=read('api-fixtures/accepted-normal.json');need(native['passed'] and native['cases']==6 and native['negative_tests']['negative_cases']==18 and native['negative_tests']['all_rejected'],'native verification')
 need((HERE/'api-fixtures/accepted-normal.json').read_bytes()==(HERE/'api-fixtures/accepted-optimized.json').read_bytes(),'native normal optimized mismatch')
 smoke=read('api-fixtures/install-smoke-accepted.json');need(smoke['passed'] and smoke['final_source_freeze'] and smoke['normal_optimized_verified_results_identical'],'install smoke status')
 for name in ('owner_observer.lua','owner_manifest.lua'):
  want=freeze['artifacts'][name]['sha256'];need(smoke['source_sha256'][name]==want,'install tested stale component '+name)
  for run in ('normal','optimized'):
   b=(HERE/'api-fixtures'/smoke[run]/name).read_bytes();need(sha(b)==want,'install snapshot differs '+name)
 for run in ('normal','optimized'):
  v=read('api-fixtures/'+smoke[run]+'/verified.json');need(v['passed'] and v['protected_unchanged'] and v['guest_instructions_executed']==0 and v['reset_rejection']=='reset_forbidden','install smoke rejected')
  need(v['hooks']==24 and v['listeners']==5 and v['all_handles_enabled'] and v['check_alive'],'install handles')
 m=read('owner_manifest.json');need(m['owner_sha256']=='b9dbab6c6ef50dfb4a435adf6dab1a6cae8b962596c9754691e0808b1e3f220c','owner payload pin')
 need(sha(bytes(m['owner_expected']))==m['owner_sha256'],'owner expected bytes')
 need(sha(bytes(m['carrier_expected']))==m['carrier_sha256']=='ee18de79ac6caa4668aacf2767d74ca9d60992484f58876ebd8d9c3be50a485b','carrier expected bytes')
 need(m['carrier_expected'][128:960]==m['owner_expected'],'carrier embedded owner')
 need(native['game_runs']==0 and native['protected_sha256_entries']==360,'scope and protection evidence')
 return dict(schema='phase76-owner-component-gate-v1',passed=True,status='COMPONENT_PASS_GAME_NOT_RUN',host_cases=156,
  native_api_cases=6,corrupted_native_evidence_rejected=18,native_data_callbacks=native['cpu_data_callbacks'],native_exec_callbacks=native['cpu_exec_callbacks'],
  native_nonoverlap_accesses=native['cpu_nonoverlap_accesses_without_hit'],native_install_smokes=2,
  source_sha256={n:freeze['artifacts'][n]['sha256'] for n in ('owner_observer.lua','owner_manifest.lua','owner_manifest.json')},
  source_freeze_sha256=sha((HERE/'source-freeze.json').read_bytes()),api_manifest_sha256=sha((HERE/'api-fixtures/acceptance-manifest.json').read_bytes()),
  api_artifacts_rehashed=len(api['artifacts']),game_runs=0,protected_hash_entries=360,production_session_guard_and_semantic_integration_proved=False)
if __name__=='__main__':print(json.dumps(verify(),indent=2,sort_keys=True))
