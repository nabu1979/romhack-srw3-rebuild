# SPDX-License-Identifier: MIT
"""Host semantic design checks only. No MIPS generation, emulation or patch path."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACTUAL_RETURN=0x80095284
DIRECTIONS={(62,7,1):0x8013C110,(7,62,2):0x8013C108}


def resolve_repo(repo=None):
    selected=repo or os.environ.get('GM_NATIVE_DESIGN_REPO')
    if selected:
        root=Path(selected).expanduser().resolve()
        if not (root/'analysis/sfc-ps1-rules/integration').is_dir():
            raise ValueError('Not a repository root: '+str(root))
        return root
    for root in (HERE,*HERE.parents):
        if (root/'analysis/sfc-ps1-rules/integration').is_dir():return root
    raise ValueError('Set GM_NATIVE_DESIGN_REPO or pass --repo to a normal repository root')


def source_gate(repo=None):
    root=resolve_repo(repo)
    evidence=json.loads((HERE/'source-evidence.json').read_text())
    for relative, expected in evidence['source_pins'].items():
        if hashlib.sha256((root/relative).read_bytes()).hexdigest()!=expected:
            raise ValueError('Changed model/evidence source: '+relative)
    return evidence


def owned_module(name, relative, repo=None):
    spec=importlib.util.spec_from_file_location(name, resolve_repo(repo)/relative)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


def specialized_core(attack_coefficient, defense_coefficient, attack_morale, defense_morale):
    """Coefficients are prepared abilities, never an expected damage constant."""
    for value in (attack_coefficient,defense_coefficient,attack_morale,defense_morale):
        if type(value) is not int or value<0:raise ValueError('Nonnegative integer required')
    if max(attack_morale,defense_morale)>200:raise ValueError('Bounded SFC morale required')
    return max(0,attack_coefficient*attack_morale-defense_coefficient*defense_morale)//10000


def routing_contract(read32, read8, read16, direction, prepared_verified=False):
    """Ordering model, NOT an implemented native guard or field validator.

    read32/read8 offsets are relative to the synthetic callee SP. read16 takes
    a synthetic result pointer. No original instructions or real RAM are read.
    prepared_verified is an explicit placeholder for the next native field gate.
    """
    if read32(0x404)!=ACTUAL_RETURN:return 'native'
    if not prepared_verified or direction not in DIRECTIONS:return 'native'
    result=read32(0x3EC)
    if result!=DIRECTIONS[direction]:return 'native'
    if read8(0x5D0)!=255 or read8(0x3D8)!=0:return 'native'
    if read16(result) not in (2,3):return 'native'
    return 'sfc_prepared_core'


def verify(repo=None):
    root=resolve_repo(repo)
    source_gate(root)
    core=owned_module('old_core','analysis/sfc-ps1-rules/integration/combat-port/connection-design/design_core.py',root)
    tail=owned_module('old_tail','analysis/sfc-ps1-rules/integration/combat-boundary/ps1-final/model.py',root)
    comparison=json.loads((root/'analysis/sfc-ps1-rules/integration/run46-profile-gate/gm-comparison.json').read_text())
    outcomes=[]
    for row,hp in zip(comparison['sfc_exchanges'],(900,800)):
        p=row['damage_core_inputs']
        ac=(10*p['attack_byte']+p['weapon_power'])*p['attack_percent']
        dc=p['defense_value']*p['defense_percent']
        d=specialized_core(ac,dc,p['attack_morale'],p['defense_morale'])
        reference=core.native_input_model(weapon=p['weapon_power'],weapon_factor=p['weapon_percent'],pilot_byte=p['attack_byte'],attack_morale=p['attack_morale'],attack_factor=p['attack_percent'],armor=p['defense_value'],defense_morale=p['defense_morale'],defense_factor=p['defense_percent'],map_factor=p['tile_percent'])
        if d!=reference or d!=row['sfc_expected_damage_core']:raise ValueError('Prepared core mismatch')
        t=tail.tail(d);final=tail.ordinary_postcore(t,hp=hp)
        if final['stored_primary']!=d or final['stored_secondary']!=d or d>=hp:raise ValueError('Conditional neutral-tail mismatch')
        outcomes.append(dict(attacker=row['attacker_map_slot'],defender=row['defender_map_slot'],attack_coefficient=ac,defense_coefficient=dc,core=d,conditional_final=d,conditional_target_hp_after=hp-d))
    return dict(schema_version=1,kind='HOST_DESIGN_MODEL_ONLY',outcomes=outcomes,source_pins_verified=True,
        native_execution_count=0,native_guard_implemented=False,native_fallback_equivalence_proven=False,
        completed_candidate_bytes=None,new_native_bytes_emitted=False,extra_runtime_state_bytes_design=0,
        complete_register_liveness_verified=False,critical_available_before_damage=True,
        later_special_neutrality='acceptance observation required; not predicted by this guard')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,help='Normal repository root; otherwise use GM_NATIVE_DESIGN_REPO or ancestor discovery')
    args=parser.parse_args()
    print(json.dumps(verify(args.repo),ensure_ascii=False,indent=2))
