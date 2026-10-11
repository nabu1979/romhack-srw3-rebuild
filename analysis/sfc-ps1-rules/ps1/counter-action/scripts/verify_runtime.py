# SPDX-License-Identifier: MIT
"""Recheck synthetic original-CPU observations with the separate Python model."""
import argparse,json
from pathlib import Path
from counter_rules import choose_ps1,hit_tail
p=argparse.ArgumentParser();p.add_argument('runtime_json',type=Path);a=p.parse_args()
r=json.loads(a.runtime_json.read_text());assert r['all_pass']
assert r['state_guard_unchanged'] and r['input_pointer_unchanged']
for c in r['cases']:
 assert c['hp_unchanged'] and c['stack_restored'] and c['pass']
 assert choose_ps1(c['half_hit'],c['half_damage'],c['hp'])==c['observed']
for c in r['hit_tail_cases']:
 assert c['spirit_unchanged'] and c['stack_restored'] and c['pass']
 assert hit_tail(c['raw_hit'],c['evade'],bool(c['spirit']&0x2000000),bool(c['spirit']&0x80000))==c['observed']
assert (len(r['cases']),len(r['hit_tail_cases']))==(96,128)
print(json.dumps({'decision_cases':96,'hit_tail_cases':128,'all_match':True}))
