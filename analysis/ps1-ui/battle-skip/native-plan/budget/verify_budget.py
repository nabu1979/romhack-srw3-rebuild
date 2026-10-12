# SPDX-License-Identifier: MIT
"""Execute only generated-instruction synthetic models; print a budget JSON."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

import native_square as native
import test_native_square as tests

HERE = Path(__file__).resolve().parent
VARIANTS = [('instrumented',False,False),('instrumented_scheduled',False,True),
            ('partitioned',True,False),('partitioned_scheduled',True,True)]


def verify():
    variants=[]
    for name,release,compact in VARIANTS:
        tests.configure(release,compact)
        result=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(tests.Tests))
        if not result.wasSuccessful():raise ValueError('Failed variant '+name)
        data=native.budget(release,compact)
        data.update(name=name,test_methods=result.testsRun,tests_passed=True)
        variants.append(data)
    source_names=['native_square.py','budget_model.py','test_native_square.py','verify_budget.py']
    return {'schema':'srw3-square-native-budget-static-validation-v1',
        'passed':True,'variants':variants,'test_methods_total':sum(v['test_methods'] for v in variants),
        'source_sha256':{name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in source_names},
        'new_game_runs':0,'game_instructions_executed':0,'media_outputs':0,
        'loader_or_ram_location_selected':False,
        'model':'Self-authored MIPS-I subset with load/branch delay, original-callee adversarial ABI contract stubs',
        'claims_not_made':['No all-scene validation','No optimum or minimum-size proof',
                           'No source-sector/allocator ownership proof','No original nested-callee stack maximum',
                           'No real R3000A pipeline/IRQ/hardware proof']}


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
