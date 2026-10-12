# SPDX-License-Identifier: MIT
"""Public-only integrity and saved-evidence consistency. No game execution."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def need(ok, message):
    if not ok: raise ValueError(message)


def sha(data): return hashlib.sha256(data).hexdigest()


def manifest(root):
    m = json.loads((root / 'publication_manifest.json').read_text())
    sums = json.loads((root / 'SHA256SUMS.json').read_text()); names = set()
    for row in m['files']:
        name = row['path']; rel = Path(name)
        need(not rel.is_absolute() and '..' not in rel.parts and not {'private', '__pycache__'} & set(rel.parts), 'Public safe path')
        need(name not in names and rel.suffix in ('.py', '.lua', '.md', '.json', '.txt'), 'Public source/text uniqueness'); names.add(name)
        path = root / name; need(path.is_file() and not path.is_symlink(), 'Public regular file')
        raw = path.read_bytes(); need(len(raw) == row['bytes'] and sha(raw) == row['sha256'] == sums[name], 'Public file integrity')
        text = raw.decode()
        forbidden = ['/' + part + '/' for part in ('workspace', 'home/agent')]
        forbidden += ['data:' + 'image/', 'base64' + ',']
        need(not any(s in text for s in forbidden), 'No private path or encoded game payload: ' + name)
    need(set(sums) == names | {'publication_manifest.json'} and sums['publication_manifest.json'] == sha((root / 'publication_manifest.json').read_bytes()), 'Exact checksum coverage')
    return m, names


def verify():
    own, names = manifest(HERE)
    producer = HERE.parent / 'native-fastforward'
    native_manifest, native_names = manifest(producer)
    dep = own['dependencies']['native-fastforward']
    need(sha((producer / 'publication_manifest.json').read_bytes()) == dep['manifest_sha256'], 'Pinned native producer package')
    artifacts = {'callback': 'audit_callback.py', 'static': 'audit_static.py', 'runtime': 'audit_runtime.py',
                 'body': 'audit_body.py', 'cold-boot': 'audit_boot.py'}
    reports = {}
    for stem, source in artifacts.items():
        report = json.loads((HERE / f'{stem}-audit.json').read_text())
        optimized = json.loads((HERE / f'{stem}-audit-optimized.json').read_text())
        need(report == optimized and report['status'] in ('PASS', 'PASS_WITH_LIMITS'), 'Normal/optimized report equality')
        need(report['audit_source_sha256'] == sha((HERE / source).read_bytes()), 'Independent audit source binding')
        reports[stem] = report
    callback, runtime, body, cold = (reports[x] for x in ('callback', 'runtime', 'body', 'cold-boot'))
    from audit_callback import public_source
    native, labels = public_source()
    need(callback['native_sha256'] == sha(native) and callback['case_count'] == callback['passed_count'] == len(callback['cases']) == 132
         and not callback['failures'], 'Nonempty complete private instruction-comparison report')
    need(callback['builder_source_sha256'] == sha((producer / 'build_hook.py').read_bytes()) and callback['mips_model_sha256'] == sha((HERE / 'mips_model.py').read_bytes()), 'Synthetic source bindings')
    expected = {'native-natural-v3': (5495, 5495, 0), 'native-held-v3': (2763, 5495, 2732),
                'native-toggle-v3': (4896, 5495, 599), 'native-start-v3': (754, 1412, 658), 'native-circle-v3': (1754, 3412, 1658)}
    need(len(runtime['runs']) == len(runtime['comparisons']) == 5 and {r['label'] for r in runtime['runs']} == set(expected), 'Five distinct native schedules')
    for r in runtime['runs']:
        need((r['callbacks'], r['logical_updates'], r['extra_updates']) == expected[r['label']], 'Saved complete runtime counts')
        need(r['logical_updates'] == r['callbacks'] + r['extra_updates'] and r['signal_positions'][-1] == [r['logical_updates'], 7], 'Runtime arithmetic and terminal signal')
    need(all(row['checks'] and all(row['checks'].values()) for row in runtime['comparisons']), 'Nonempty passing comparisons')
    need(len(runtime['damaged_evidence_rejections']) == 12 and all(r['rejected'] and r['reason'] for r in runtime['damaged_evidence_rejections'].values()), 'Semantic missing/damaged evidence rejection')
    for name, digest in runtime['native_source_sha256'].items(): need(name in native_names and sha((producer / name).read_bytes()) == digest, 'Runtime producer source closure')
    need([r['shape'] for r in body['native_body_representatives']] == [53, 54, 55, 56, 57]
         and all(r['exact_equality_to_previously_viewed_pixels'] for r in body['native_body_representatives']), 'Five unchanged reviewed body representatives')
    need((cold['logical_updates'], cold['callbacks'], cold['startup_prefix_updates'], cold['exact_visual_object_suffix_updates'], cold['exact_suffix_subvm_invocations']) == (5497, 2764, 2, 5495, 135388), 'Cold startup and common suffix distinguished')
    need(cold['observer_pc_gpr_ram_writes'] == 0 and cold['snapshot_or_external_exe_loaded'] is False and cold['single_cleanup_chain'], 'Cold genuine native launch report')
    need(cold['native_envelope_source_sha256'] == sha((HERE / 'audit_runtime.py').read_bytes()), 'Cold native envelope source')
    for name, digest in cold['source_sha256'].items(): need(name in native_names and sha((producer / name).read_bytes()) == digest, 'Cold source closure')
    return {'status': 'PASS', 'review_files': len(names), 'producer_files': len(native_names),
            'private_inputs_required': False, 'runtime_reexecuted': False,
            'scope': 'public file/source integrity and saved semantic consistency only; public unittest executes separate synthetic contracts'}


if __name__ == '__main__': print(json.dumps(verify(), indent=2))
