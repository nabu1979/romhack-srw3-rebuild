# SPDX-License-Identifier: MIT
"""Narrow read-only source evidence for active pilot ID60; no name inference."""
import argparse, hashlib, json
from pathlib import Path
from build_fixture import audit, BASE, SOURCE_SHA

def inspect(source):
    b,_=audit(source)
    ranges=[('barrier',0x80097cec,0x80097f44),('evasion',0x80098034,0x80098140),
            ('half_special',0x80098140,0x80098224),('half_coefficients_60_68',0x80122748,0x80122751)]
    def data(a,z):return b[a-BASE+2048:z-BASE+2048]
    return dict(source_sha256=SOURCE_SHA,scope='Static bounded ID60 evidence only; not original-helper CPU execution',
      ranges=[dict(name=n,start=hex(a),end_exclusive=hex(z),sha256=hashlib.sha256(data(a,z)).hexdigest()) for n,a,z in ranges],
      half_special=dict(first_gate='defender prepared unit +0x198 bit27',gate_pc='0x8009814c',
        pilot_scan='first matching unsigned ID60..68 in four defender pilot +0x1e bytes',scan_pc='0x80098164',
        coefficient_address_for_id60='0x80122748',coefficient_for_id60=data(0x80122748,0x80122749)[0],
        zero_coefficient_returns=0,sixteen_coefficient_returns=1,otherwise_calls_rng='0x8010a7f0',
        successful_consumer='0x800954c8: unsigned damage half, then result bits7..8',
        enclosing_call_exclusions=['actual result mode bits4..5 equal0x20','opposite action byte0xfb']),
      barrier=dict(pilot_60_direct_scan=False,scans='prepared unit trait IDs1/2/3 and equipment IDs16/7; weapon bit9 gates them'),
      evasion=dict(pilot_60_direct_scan=False,pilot_ids=[69,77],first_gate='defender prepared +0x198 bit26',additional_gate='attacker selected weapon +0x32 bit11'),
      limitation='Active pilot ID60 alone does not prove half-special eligibility or activation. Need prepared+198 and helper return/RNG; no Japanese label or probability claim.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    if a.output.exists() or a.output.is_symlink():raise ValueError('Output must be new')
    r=inspect(a.source)
    with a.output.open('x') as f:f.write(json.dumps(r,indent=2)+'\n')
