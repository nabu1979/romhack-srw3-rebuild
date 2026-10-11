# SPDX-License-Identifier: MIT
"""Compare bounded final-damage rules on the same declared core, not live battles.

Only imports self-authored models from adjacent folders. No game bytes, emulator,
RNG call, map conversion, source modification, or policy selection is performed.
"""
from pathlib import Path
import argparse, importlib.util, json
HERE = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sfc = module('comparison_sfc_final', HERE.parent/'sfc-final/final_damage.py')
ps1 = module('comparison_ps1_final', HERE.parent/'ps1-final/model.py')


def cases():
    return [
        dict(name='prepared650_neutral', core=650),
        dict(name='prepared650_defend', core=650, defend=True),
        dict(name='prepared650_critical', core=650, critical=True),
        dict(name='prepared650_heat', core=650, heat=True),
        dict(name='prepared650_heat_and_critical', core=650, heat=True, critical=True),
        dict(name='odd651_defend_critical', core=651, defend=True, critical=True),
        dict(name='odd651_defend_heat_critical', core=651, defend=True, heat=True, critical=True),
        dict(name='zero_core_hit', core=0),
        dict(name='one_core_defend_hit', core=1, defend=True),
        dict(name='core10000_neutral', core=10000),
        dict(name='core10000_critical', core=10000, critical=True),
        dict(name='equal_current_hp', core=650, hp=650),
        dict(name='current_hp_zero', core=650, hp=0),
    ]


def compare(case):
    unknown=set(case)-{'name','core','hp','defend','heat','critical'}
    if unknown: raise ValueError('Unsupported fields: '+','.join(sorted(unknown)))
    hp=case.get('hp',65535)
    defend=case.get('defend',False)
    heat=case.get('heat',False)
    critical=case.get('critical',False)
    if any(type(v) is not bool for v in (defend,heat,critical)):
        raise ValueError('Flags require bool')
    left=sfc.ordinary_final(core_damage=case['core'], current_hp=hp,
                           hit=True, defend=defend, critical=heat or critical)
    returned=ps1.tail(case['core'])
    right=ps1.ordinary_postcore(returned,
        attacker_flags=ps1.HOT_BLOOD if heat else 0,
        result_flags=2 | (4 if critical else 0) | (0x20 if defend else 0), hp=hp)
    return {'input':case, 'sfc_final':left,
            'ps1_base_tail_return':returned,'ps1_outer':right,
            'damage_difference_ps1_minus_sfc':right['stored_primary']-left['damage_result'],
            'same_damage':right['stored_primary']==left['damage_result']}


def build():
    rows=[compare(c) for c in cases()]
    return {'schema_version':1,
        'scope':'Same declared prepared core; selected ordinary hit-path models. Not the different native base formulas, a live battle, or a ported game.',
        'controls':{'hit':True,'special_helpers':'neutral zero adapters',
                    'weapon_bit9':0,'linked_target':'none','mercy':False,
                    'critical_selection':'explicit booleans, not RNG or live flag translation'},
        'heat_contract':'SFC heat and random critical choose one doubled branch. PS1 heat precedes and can stack with critical.',
        'prediction_half':'Not used here. Native tail prediction-half is separate from outer actual defend.',
        'case_count':len(rows),'cases':rows,
        'limits':['No SFC-to-PS1 status-ID adoption',
                  'No unsupported PS1 soul equivalence selected',
                  'No weapon upgrade-stage policy selected',
                  'No live terrain-slot conversion or natural enqueue executed',
                  'Model comparison; original CPU and candidate CPU evidence is in sibling packages']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path)
    a=p.parse_args(); text=json.dumps(build(),ensure_ascii=False,indent=2)+'\n'
    if a.output:
        if a.output.exists() or a.output.is_symlink():raise ValueError('Output must be new')
        with a.output.open('x') as f:f.write(text)
    else:print(text,end='')

if __name__=='__main__':main()
