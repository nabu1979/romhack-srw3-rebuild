# SPDX-License-Identifier: MIT
import argparse
import io
import json
import unittest
from pathlib import Path
from inspect_state_lifetime import inspect, require, sha
from safe_output import reject_input_alias, write_json
from test_effective_address import EffectiveAddressTests
from test_state_lifetime import ArithmeticTests, OutputProtectionTests


def main():
    p=argparse.ArgumentParser(description='Recompute bounded lifetime evidence and run dummy-only output protection tests')
    p.add_argument('exe');p.add_argument('scenario');p.add_argument('--evidence',required=True);p.add_argument('--output',required=True)
    args=p.parse_args();inputs=[Path(args.exe),Path(args.scenario)];protected=inputs+[Path(args.evidence)]
    reject_input_alias(args.output,protected)
    initial=[path.read_bytes() for path in protected]
    calculated=inspect(*initial[:2])
    require(calculated==json.loads(initial[2]),'Evidence differs from recomputation')
    require(calculated==inspect(*initial[:2]),'Recomputation not deterministic')
    rejects=[]
    for i,name in enumerate(['exe','scenario']):
        altered=[bytearray(b) for b in initial[:2]]
        altered[i][-1]^=1
        try:inspect(*altered)
        except ValueError as error:
            require(str(error)=='Input revision/hash mismatch','Unexpected negative failure')
            rejects.append(dict(input=name,in_memory_mutation_rejected=True))
        else:raise ValueError('Mutated input accepted')
    groups={}
    for cls in [EffectiveAddressTests,ArithmeticTests,OutputProtectionTests]:
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(cls)
        result=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
        require(result.wasSuccessful(),cls.__name__+' failed')
        groups[cls.__name__]=dict(tests=result.testsRun,passed=True)
    require([sha(path.read_bytes()) for path in protected]==[sha(b) for b in initial],'Input/evidence changed during validation')
    result=dict(status='passed',span_gates=len(calculated['static_span_gates']),
                independently_checked_lui_addresses=len(calculated['lui_address_audit']),
                independently_checked_intersections=len(calculated['intersections']),
                test_groups=groups,negative_input_controls=rejects,saved_evidence_matches=True,
                deterministic=True,inputs_and_evidence_unchanged=True,game_execution=False,
                phase_reuse_proven=False,original_save_or_memory_card_accessed=False)
    write_json(args.output,result,protected)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
