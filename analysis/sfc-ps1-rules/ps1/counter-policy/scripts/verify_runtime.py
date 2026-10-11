# SPDX-License-Identifier: MIT
import argparse,json
from pathlib import Path
from policy_rules import ps1_primary,CHOICE
p=argparse.ArgumentParser();p.add_argument('runtime_json',type=Path);a=p.parse_args()
r=json.loads(a.runtime_json.read_text());assert r['all_pass'] and r['state_guards_unchanged'];pairs={}
for c in r['cases']:
 expected=ps1_primary(c['mode'],c['hit_nonzero'],c['damage'],c['hp'],c['attacker_level'],c['defender_level'],c['special_gate'])==CHOICE
 assert c['observed']==int(expected) and c['pass'] and c['inputs_unchanged']
 key=tuple(c[k] for k in ('mode','hit_nonzero','damage','hp','attacker_level','defender_level','special_gate'))
 pairs.setdefault(key,[]).append((c['max_hp'],c['observed']))
assert len(r['cases'])==108 and len(pairs)==54
for values in pairs.values():assert values[0][1]==values[1][1] and sorted(v[0] for v in values)==[100,1000]
print(json.dumps({'cases':108,'all_match':True,'maximum_hp_invariance_pairs':54}))
