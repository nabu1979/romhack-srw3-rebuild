#!/usr/bin/env python3
# Private authored test helper; no new license grant.
# Feed an existing source resource through a pipe. No extraction/file write.
import importlib.util, subprocess, sys, json, struct
from pathlib import Path
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('attack_source',root/'public/sfc-normal-attack-selection-plan/verify_sources.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
where,asset=m.read_map_effect(root/'private/decoded/SRW3_UI_20261013.bin')
if where!=(232428,53889):raise SystemExit('resource identity')
rows=json.loads((root/'public/sfc-normal-dispatch-contract-v3/evaluation.json').read_text())['results']
cases=[]
for row in rows:
 if row.get('model_error') or row.get('unresolved') or row.get('unknown_return') or len(row['operand_offsets'])!=1:raise ValueError('source evaluation incomplete')
 delta=row['operand_offsets'][0]
 if not isinstance(delta,int):raise ValueError('source operand unknown')
 for raw in row['returns']:cases.append((int(row['script'],16),int(raw,16),delta&0xffffffff))
move=json.loads((root/'public/sfc-normal-move-action-source/evaluation.json').read_text())['nodes']
for row in move:
 for case in row['cases']:cases.append((int(row['script'],16),int(case['raw'],16),case['operand_delta']&0xffffffff))
payload=asset+struct.pack('<I',len(cases))+b''.join(struct.pack('<III',*x) for x in cases)
raise SystemExit(subprocess.run(sys.argv[1:],input=payload).returncode)
