# SPDX-License-Identifier: MIT
"""Independent check of saved pilot level digit-output observations."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('results',type=Path);a=p.parse_args()
r=json.loads((a.results/'runtime.json').read_text());m=json.loads((a.results/'source-integrity.json').read_text());run=json.loads((a.results/'run.json').read_text())
assert len(r['cases'])==len(m['levels'])==12
for row,n in zip(r['cases'],m['levels']):
 expected=str(n)
 assert row['effective_level']==n and row['UI_digits']==expected and row['UI_digit_count']==len(expected)
 assert row['UI_cursor']==int(m['ring_base'],16)+len(expected)
 assert row['input_word']==0xa500a5a5+(n<<16)
 assert row['outside_output_unchanged'] and row['pass']
assert r['all_pass'] and m['original_payload_unchanged'] and m['slice']['copy_byte_identical']
assert not m['retail_entry_executed'] and not m['whole_UI_executed']
assert run['returncode']==0 and not run['timed_out']
print(json.dumps(dict(cases=12,all_pass=True,numeric_offset=0,scope='UI caller slice and original numeric output routines, not whole UI')))
