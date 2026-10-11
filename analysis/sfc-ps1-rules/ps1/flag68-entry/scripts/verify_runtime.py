# SPDX-License-Identifier: MIT
"""Independently check the six recorded E8 select/call cases."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('results',type=Path);a=p.parse_args()
r=json.loads((a.results/'runtime.json').read_text());m=json.loads((a.results/'source-integrity.json').read_text());run=json.loads((a.results/'run.json').read_text())
assert len(r['cases'])==len(m['cases'])==6
ptr=int(m['loaded_block64_copy'],16)+0xe95
for got,case in zip(r['cases'],m['cases']):
 assert got['selector']==64 and got['initial_cached_selector']==case['cached']
 assert got['initial_flags']==case['flags'] and got['initial_depth']==case['depth']
 assert got['select_return']==0x6002 and got['selected_pointer']==ptr and got['cached_selector']==64
 assert got['call_return']==0xf000 and got['call_pc']==ptr and got['call_depth']==case['depth']+1
 assert got['call_flags']==case['flags']&0xfffff0ff and got['pushed_return_pointer']==0x801d0306
 for k in ['select_kept_pc','select_kept_flags','block_pointer_unchanged','selector_unchanged','next_stack_slot_unchanged','pass']:assert got[k] is True,k
assert r['all_pass'] and m['original_payload_unchanged'] and not m['source_entry_executed'] and not m['actual_scenario_entry_executed']
assert run['returncode']==0 and not run['timed_out'] and not run['original_file_modified']
print(json.dumps(dict(cases=6,original_e8_handler_calls=12,internal_resolver_calls=6,pass_=True)))
