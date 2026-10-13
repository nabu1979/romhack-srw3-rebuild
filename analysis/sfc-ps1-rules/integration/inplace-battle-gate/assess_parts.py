# SPDX-License-Identifier: MIT
"""Host-only audit of existing self-authored parts, never a patch generator.

The measured sums are not assembled candidates or a size-impossibility proof.
This deliberately has no native-output path: the proposed run46 profile did not
pass its semantic acceptance gates.
"""
import hashlib
import importlib.util
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTEGRATION_ROOT = Path(os.environ.get('INPLACE_GATE_INTEGRATION_ROOT', str(HERE.parent))).resolve()
SOURCE_REF = '30912795963b1986190432d82f09f050d7a34555'
SOURCE_PINS = {
    'combat-port/connection-design/design_core.py': '8dfe1ca32581110e42a67ae24883c0b1ca4890bbc516cfdd7a7197d875277ec0',
    'combat-boundary/ps1-final/sfc_candidate.py': 'd0244765ad6357f3e0f2bac1c51fa6c3429af2fb9ff148eeea832e48eeb59c59',
}


def verify_source(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('Existing self-authored source identity differs: ' + str(path))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def assess():
    for relative, expected in SOURCE_PINS.items():
        verify_source(INTEGRATION_ROOT / relative, expected)
    core = module('phase63_core', INTEGRATION_ROOT / 'combat-port/connection-design/design_core.py')
    final = module('phase63_final', INTEGRATION_ROOT / 'combat-boundary/ps1-final/sfc_candidate.py')
    payload, _, _, active = core.generate()
    final_bytes = final.generate()
    span = core.END - core.START
    return {
        'schema_version': 1,
        'source_ref': SOURCE_REF,
        'source_pins': SOURCE_PINS,
        'profile': 'run46-freeze-beam',
        'profile_gate': 'BLOCKED_SFC_TARGET_CATEGORY',
        'native_profile_accepted': False,
        'native_expected_damage': None,
        'span_bytes': span,
        'core_active_bytes': active,
        'core_padding_bytes': len(payload) - active,
        'core_sha256': hashlib.sha256(payload).hexdigest(),
        'final_bytes': len(final_bytes),
        'final_sha256': hashlib.sha256(final_bytes).hexdigest(),
        'core_plus_final_bytes_before_glue': active + len(final_bytes),
        'core_plus_final_overflow_before_glue': active + len(final_bytes) - span,
        'verbatim_original_plus_core_bytes_before_glue': span + active,
        'load_delay': core.audit()['load_delay_audit'],
        'hilo_spacing': core.audit()['mfhilo_two_instruction_audit'],
        'memory_writes': core.audit()['memory_writes'],
        'complete_guarded_candidate_bytes': None,
        'native_output_emitted': False,
        'size_impossibility_proven': False,
        'five_caller_fallback_proven': False,
        'live_input_adapter_present': False,
        'target_profile_guard_present': False,
        'native_execution_count': 0,
        'interpretation': 'Encoded component lengths only; no complete guarded candidate or general 312-byte impossibility claim.',
    }


def require_native_candidate():
    raise ValueError('No accepted run46 profile, complete guard, or preserved five-caller fallback exists in this assessment')


if __name__ == '__main__':
    import json
    print(json.dumps(assess(), indent=2))
