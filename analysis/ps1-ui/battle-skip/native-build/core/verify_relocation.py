# SPDX-License-Identifier: MIT
"""Relocation, loader-handoff and generated-CPU contract tests; no game run."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

import build_core as build
import relocatable_square as native
import test_core_behavior as behavior
from core_model import Machine

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
FROZEN=ROOT/'battle-skip/native-plan/budget'
PRIVATE_BASE=None
PUBLIC_PROVENANCE=json.loads((HERE/'public-provenance.json').read_text())


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(data):return hashlib.sha256(data).hexdigest()


def frozen_hashes():
    manifest=(FROZEN/'SHA256SUMS.json').read_bytes()
    expected=PUBLIC_PROVENANCE['repo_budget']
    need(sha(manifest)==expected['sha256sums_sha256'],
         'Current published budget manifest required; use --budget-dir for local export testing')
    pins=json.loads(manifest)
    need(pins==expected['artifact_sha256'],'Published budget manifest content matches provenance')
    actual={name:sha((FROZEN/name).read_bytes()) for name in pins}
    need(actual==pins,'Published budget artifacts remain byte-identical')
    return actual


def control_targets(g):
    code={r['pc']:r['word'] for r in g['rows']};branches=jumps=0
    external=set(native.CALLEES.values())|{0x8006A7AC,0x80069ADC,0x80069B00,
        0x80069D48,0x80069858,0x800D5668}
    for row in g['rows']:
        pc,w=row['pc'],row['word'];op=w>>26
        if op in (4,5):
            immediate=w&0xFFFF
            if immediate&0x8000:immediate-=65536
            need(pc+4+4*immediate in code,'Every relative branch lands on generated code')
            branches+=1
        elif op in (2,3):
            destination=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
            need(destination in code or destination in external,'Only declared internal/original direct jump targets')
            jumps+=1
    materializations=[]
    for i,row in enumerate(g['rows'][:-1]):
        w=row['word'];q=g['rows'][i+1]['word']
        if w>>26==15 and (w>>16)&31==native.R['t0'] and q>>26==13 and \
           (q>>21)&31==native.R['t0'] and (q>>16)&31==native.R['t0']:
            if ((w&65535)<<16)|(q&65535)==g['state_base']:
                materializations.extend((i,i+1))
    need(materializations,'State address is actually materialized by LUI/ORI')
    return {'branches':branches,'direct_jumps':jumps,'state_materialization_instruction_indices':materializations}


def compare_relocation(reference,current):
    a,b=reference['rows'],current['rows']
    need(len(a)==len(b)==977,'3908B relocation must retain instruction count')
    delta=current['code_base']-reference['code_base']
    mats=set(control_targets(reference)['state_materialization_instruction_indices'])
    need(mats==set(control_targets(current)['state_materialization_instruction_indices']),
         'State materialization locations are unchanged')
    changes={'jumps':0,'state_immediates':0}
    for index,(x,y) in enumerate(zip(a,b)):
        need(y['pc']==x['pc']+delta,'Every generated PC has one relocation delta')
        wx,wy=x['word'],y['word'];op=wx>>26
        need(wy>>26==op,'Relocation never changes an opcode')
        if op in (2,3):
            tx=((x['pc']+4)&0xF0000000)|((wx&0x3FFFFFF)<<2)
            ty=((y['pc']+4)&0xF0000000)|((wy&0x3FFFFFF)<<2)
            internal=reference['code_base']<=tx<reference['code_base']+len(reference['helper'])
            need(ty==tx+(delta if internal else 0),'Internal calls relocate; external original calls stay fixed')
            changes['jumps']+=int(wx!=wy)
        elif index in mats:
            need(wx&0xFFFF0000==wy&0xFFFF0000,'Only state LUI/ORI immediates relocate')
            changes['state_immediates']+=int(wx!=wy)
        else:
            need(wx==wy,'All nonrelocation instruction words remain identical')
    for name,address in reference['labels'].items():
        need(current['labels'][name]==address+delta,'Every helper label relocates')
    for old,new in zip(reference['hooks'],current['hooks']):
        need(old['site']==new['site'] and old['resume']==new['resume'] and old['words'][1]==new['words'][1],
             'Original hook sites/delay instructions/resume PCs unchanged')
    return changes


def check_store_writes(machine,manifest,entry_sp,frame):
    build.validate_entry_stack(entry_sp=entry_sp,frame_bytes=frame,
        owner_base=manifest['owner']['begin'],owner_size=manifest['owner']['bytes'])
    policy={row['pc']:row for row in manifest['native_store_policy']}
    for pc,address,width,value in machine.writes:
        need(pc in policy,'Every dynamic core store has an exact-PC policy')
        row=policy[pc];need(row['width']==width,'Store width matches policy')
        if row['address_kind']=='exact':need(address==row['address'],'Original-slot exception is exact')
        elif row['address_kind']=='bounded':
            need(row['begin']<=address and address+width<=row['end_exclusive'],'Dedicated state store remains inside64B')
        else:need(entry_sp-frame<=address and address+width<=entry_sp,'Only the actual ABI stack frame')


class RelocationTests(unittest.TestCase):
    def test_stack_exception_cannot_alias_core_owner(self):
        for sp in (0x801F6008,0x801F7000,0x801F7080,0x801FFF04):
            with self.assertRaises(ValueError):
                build.validate_entry_stack(entry_sp=sp,frame_bytes=128,
                    owner_base=build.OWNER_BASE,owner_size=4096)
        row=build.validate_entry_stack(entry_sp=0x801FFF00,frame_bytes=128,
            owner_base=build.OWNER_BASE,owner_size=4096)
        self.assertEqual(row['begin'],0x801FFE80)

    def test_candidate_owner_layout_and_init_payload(self):
        x=build.candidate();m=x['manifest'];g=x['generated']
        self.assertEqual(len(x['payload']),4096)
        self.assertEqual(m['code']['begin'],0x801F6004)
        self.assertEqual(m['code']['end_exclusive'],0x801F6F48)
        self.assertEqual(m['state']['begin'],0x801F6FC4)
        self.assertEqual(m['state']['end_exclusive'],0x801F7004)
        self.assertEqual(m['padding_total_bytes'],124)
        self.assertFalse(m['owner']['placement_safety_validated'])
        self.assertEqual(sha(x['payload']),PUBLIC_PROVENANCE['expected_candidate_payload_sha256'])
        self.assertEqual(sha(g['helper']),PUBLIC_PROVENANCE['expected_candidate_code_sha256'])
        self.assertEqual(m['hooks'],PUBLIC_PROVENANCE['expected_candidate_hooks'])
        cpu=Machine(g,'init_entry',seed=7)
        cpu.put_bytes(build.OWNER_BASE,x['payload'])
        before=cpu.snapshot();cpu.run([before['r'][31]])
        self.assertEqual(cpu.snapshot(),before)
        self.assertEqual(cpu.min_sp,before['r'][29]-64)
        self.assertEqual(cpu.get_bytes(build.OWNER_BASE,4096),x['initialized_payload'])
        check_store_writes(cpu,m,before['r'][29],64)
        self.assertEqual(sha(cpu.get_bytes(build.STATE_BASE,64)),m['state']['after_init_sha256'])

    def test_frozen_symbolic_bytes_unchanged(self):
        old=json.loads((FROZEN/'variants.json').read_text())
        for release,compact,name in ((False,False,'instrumented'),(True,True,'partitioned_scheduled')):
            g=native.generate(release,compact)
            expected=next(v for v in old['variants'] if v['name']==name)
            self.assertEqual(sha(g['helper']),expected['helper_sha256'])

    def test_relocation_word_whitelist_and_signed_low_halves(self):
        reference=native.generate(True,True)
        for code,state in ((build.OWNER_BASE,build.STATE_BASE),
                           (0x801E7804,0x801E87C4),(0x801EF804,0x801F07C4)):
            g=native.generate(True,True,code_base=code,state_base=state)
            compare_relocation(reference,g)
        # The middle case deliberately has the state low16 sign bit set.
        self.assertTrue(0x87C4&0x8000)

    def test_bad_relocations_and_owner_bounds_rejected(self):
        for code,state in ((0x801F6005,build.STATE_BASE),
                           (build.OWNER_BASE,build.STATE_BASE+1),
                           (0xA01F6004,0xA01F6FC4),(0x8FFFFFFC,0x81010000),
                           (build.OWNER_BASE,build.OWNER_BASE+4)):
            with self.assertRaises(ValueError):native.generate(True,True,code_base=code,state_base=state)
        for kw in ({'state_base':0x801F7004},{'code_base':0x801F6000},
                   {'owner_size':8192},{'owner_base':0x80200000}):
            values=dict(code_base=build.OWNER_BASE,state_base=build.STATE_BASE,
                        owner_base=build.OWNER_BASE,owner_size=4096);values.update(kw)
            with self.assertRaises(ValueError):build.build_core(**values)

    def test_candidate_per_pc_store_contract_with_original_calls_separate(self):
        behavior.configure(True,True,code_base=build.OWNER_BASE,state_base=build.STATE_BASE)
        manifest=build.candidate()['manifest']
        for kind in ('input','adapter','reset'):
            cpu=behavior.adapter() if kind=='adapter' else behavior.base(kind,native.PROMPT)
            if kind=='input':cpu.put(build.STATE_BASE+8,1);behavior.buttons(cpu)
            start_sp=cpu.r[native.R['sp']];cpu.run_kind(kind)
            check_store_writes(cpu,manifest,start_sp,128 if kind=='adapter' else 64)
            for _,address,width,_ in cpu.writes:
                self.assertFalse(0x801F6004<=address<0x801F6FC4)
            if kind=='adapter':self.assertEqual(len(cpu.original_calls),54)

    def test_existing_integrated_boot_hook_gates_readonly(self):
        if PRIVATE_BASE is None:
            self.skipTest('Private BOOT input not supplied; enable only with --private-base')
        path=PRIVATE_BASE/'episode-title/native-title-cache-integration/private/build-01/boot.exe'
        before=path.read_bytes();self.assertEqual(sha(before),build.BOOT_SHA256)
        for address,words in build.OLD_WORDS.items():
            self.assertEqual(list(struct.unpack_from('<II',before,address-0x8000F800)),words)
        # Original branch-delay instruction replayed in return_entry must match.
        self.assertEqual(struct.unpack_from('<I',before,0x80069AFC-0x8000F800)[0],0x00032303)
        # The cache hook is already installed; a core hook must never overwrite it.
        current=struct.unpack_from('<I',before,0x80069D30-0x8000F800)[0]
        self.assertEqual(current>>26,2)
        self.assertNotIn(0x80069D30,build.OLD_WORDS)
        self.assertEqual(path.read_bytes(),before)


def verify(*,private_base=None,budget_dir=None):
    global PRIVATE_BASE,FROZEN
    PRIVATE_BASE=Path(private_base).resolve() if private_base is not None else None
    FROZEN=Path(budget_dir).resolve() if budget_dir is not None else ROOT/'battle-skip/native-plan/budget'
    before=frozen_hashes()
    cases=[]
    placements=[('symbolic',0x81000000,0x81010000),
                ('candidate',build.OWNER_BASE,build.STATE_BASE),
                ('signed_low16_stress',0x801E7804,0x801E87C4),
                ('lui_carry_stress',0x801EF804,0x801F07C4)]
    reference=native.generate(True,True)
    for name,code,state in placements:
        behavior.configure(True,True,code_base=code,state_base=state)
        result=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(behavior.Tests))
        need(result.wasSuccessful(),'Relocated behavior model: '+name)
        g=native.generate(True,True,code_base=code,state_base=state)
        cases.append({'name':name,'code_base':code,'state_base':state,'code_bytes':len(g['helper']),
                      'test_methods':result.testsRun,'passed':True,'helper_sha256':sha(g['helper']),
                      'relocation_changes':compare_relocation(reference,g),
                      'control_targets':control_targets(g)})
    extra=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(RelocationTests))
    need(extra.wasSuccessful(),'Relocation/handoff negative tests')
    need(frozen_hashes()==before,'Published budget unchanged after all tests')
    expected_skips=1 if PRIVATE_BASE is None else 0
    need(len(extra.skipped)==expected_skips,'Exactly the explicit private BOOT gate may skip')
    x=build.candidate()
    return {'schema':'srw3-square-core-relocation-validation-v1','passed':True,
        'placements':cases,'relocation_handoff_test_methods':extra.testsRun,
        'test_methods_total':sum(c['test_methods'] for c in cases)+extra.testsRun,
        'test_methods_passed':sum(c['test_methods'] for c in cases)+extra.testsRun-len(extra.skipped),
        'test_methods_skipped':len(extra.skipped),
        'skips':[{'test':str(test),'reason':reason} for test,reason in extra.skipped],
        'private_boot_input_supplied':PRIVATE_BASE is not None,
        'private_boot_readonly_test': 'passed' if PRIVATE_BASE is not None else 'skipped',
        'candidate_payload_sha256':x['manifest']['payload_sha256'],
        'candidate_code_sha256':x['manifest']['code']['sha256'],
        'candidate_initialized_state_sha256':x['manifest']['state']['after_init_sha256'],
        'source_sha256':{name:sha((HERE/name).read_bytes()) for name in ('relocatable_square.py','build_core.py',
            'core_model.py','test_core_behavior.py','verify_relocation.py','provenance.json','public-provenance.json')},
        'repo_budget_manifest_sha256':PUBLIC_PROVENANCE['repo_budget']['sha256sums_sha256'],
        'published_budget_artifacts_unchanged':True,
        'candidate_payload_code_and_all_five_hooks_match_original_core':True,
        'new_game_runs':0,'original_game_instruction_execution':False,
        'media_outputs':0,'placement_safety_validated':False,
        'notes':['Generated instructions run only in the self-authored subset model.',
                 'Original consumer behavior and ABI are synthetic contract stubs.',
                 'RAM/heap/stack ownership and the temporary EXE wrapper remain separate runtime gates.']}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private-base',type=Path,
        help='Explicit private recovery root; only this enables the read-only BOOT test')
    parser.add_argument('--budget-dir',type=Path,
        help='Explicit directory for the pinned current published budget; default is repo sibling')
    args=parser.parse_args()
    print(json.dumps(verify(private_base=args.private_base,budget_dir=args.budget_dir),indent=2))
