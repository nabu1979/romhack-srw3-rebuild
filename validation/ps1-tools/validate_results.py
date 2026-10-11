# SPDX-License-Identifier: MIT
"""Validate recorded outcomes, explicitly preserving known PS1 incompatibilities."""
import json
import pathlib
root=pathlib.Path(__file__).resolve().parent
j=json.loads((root/'evidence/mips-probe.json').read_text())
rows={r['name']:r for r in j['cases']}
controls=['branch_taken','branch_not_taken','jal_link_delay',
          'load_delay_nop_control','load_followed_by_same_register_write']
assert all(rows[n]['step_ok'] and rows[n]['matches_ps1_expectation'] for n in controls)
hazard=rows['load_delay_hazard']
assert hazard['step_ok'] and not hazard['matches_ps1_expectation']
assert hazard['expected_ps1_no_irq']['v0']==0x11 and hazard['observed']['v0']==0x22
assert hazard['observed']['v1']==0x22
gte=rows['gte_rtps']
assert not gte['step_ok'] and 'copFunction' in gte['error']
assert [o['first_byte'] for o in j['overlays']]==[1,2]
assert len(set(o['address_space'] for o in j['overlays']))==2
result={'record_integrity':'passed','control_cases_passed':len(controls),
        'load_delay_ps1_conformance':False,'gte_execution_supported':False,
        'independent_ps1_emulator_validated':False,
        'overall_ps1_toolchain_approved':False,
        'overlay_static_separation_verified':True}
(root/'evidence/validation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
