# SPDX-License-Identifier: MIT
"""Read-only independent audit of saved bounded CPU evidence and owned sources.

No emulator execution, source changes, or binary output. Any generated fixture is
kept only in memory. The output contains hashes, counts, numeric checks and limits.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import struct
import sys

HERE = Path(__file__).resolve().parent
BOUNDARY = HERE.parent
PROJECT = BOUNDARY.parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def read_json(path):
    return json.loads(path.read_text())


def audit(project=PROJECT, boundary=BOUNDARY, fixtures=BOUNDARY):
    rom_path = project/'private/inputs/sfc/Dai-3-ji Super Robot Taisen (Japan).sfc'
    exe_path = project/'private/inputs/ps1-extracted/boot.exe'
    rom, exe = rom_path.read_bytes(), exe_path.read_bytes()
    require(sha(rom) == '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34', 'Wrong ROM')
    require(sha(exe) == 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7', 'Wrong EXE')
    sfc = boundary/'sfc-final'
    ps1 = boundary/'ps1-final'
    sys.path.insert(0, str(sfc))
    sfc_runner = load('saved_sfc_runner', sfc/'run_final.py')
    sfc_report = read_json(sfc/'final-runtime-results.json')
    fresh, cases, spans, patches = sfc_runner.build(rom)
    require(sha(fresh) == sfc_report['fixture_sha256'], 'SFC current builder differs from CPU fixture')
    require(spans == sfc_report['spans'], 'SFC span evidence differs')
    require(patches == sfc_report['private_patch_ranges'], 'SFC patch ranges differ')
    require(len(cases) == sfc_report['case_count'] == sfc_report['passed'] == 77, 'SFC case count mismatch')
    sfcrun = fixtures/'sfc-final/private-run06-readback-optimized'
    fixture = (sfcrun/'fixture.sfc').read_bytes()
    wram = (sfcrun/'result.wram').read_bytes()
    require(fixture == fresh, 'Saved SFC fixture differs from current builder')
    require(len(wram) == 0x20000, 'Saved WRAM size mismatch')
    require(struct.unpack_from('<HH', wram, 0x2f00) == (0x5346, 77), 'WRAM completion marker mismatch')
    for index, case in enumerate(cases):
        actual = list(struct.unpack_from('<6H', wram, 0x3000+index*12))
        published = sfc_report['cases'][index]
        require(case['expected'] == actual == published['actual_bsnes'], 'SFC saved observation mismatch')
        require(all(published[k] == case[k] for k in case), 'SFC report input/model differs from current builder')
    require(sha((fixtures/'sfc-final/private-build-readback/final-probe').read_bytes()) == sfc_report['frontend_sha256'],
            'Final frontend binary hash mismatch')
    require(read_json(sfcrun/'stdout.json') == sfc_report['frontend_runtime'], 'Frontend runtime evidence differs')
    require((fixtures/'sfc-final/private-run05-readback/result.wram').read_bytes() == wram,
            'Normal and optimized SFC execution observations differ')
    sys.path.insert(0, str(ps1))
    verifier = load('saved_ps1_verifier', ps1/'verify_fixture.py')
    candidate = load('saved_ps1_candidate', ps1/'sfc_candidate.py')
    psrun = fixtures/'ps1-final/private/run06'
    manifest_raw = (psrun/'probe-manifest.json').read_bytes()
    observed_raw = (psrun/'observed.json').read_bytes()
    manifest, observed = json.loads(manifest_raw), json.loads(observed_raw)
    fixture = (psrun/'probe.exe').read_bytes()
    psreport = read_json(ps1/'final-runtime-results.json')
    run = read_json(psrun/'run.json')
    require(run['returncode'] == 0 and run['timed_out'] is False and run['interpreter'] is True,
            'PS1 saved runtime did not complete')
    require(sha(fixture) == manifest['fixture_sha256'] == psreport['fixture_sha256'], 'PS1 fixture hash mismatch')
    require(sha(manifest_raw) == psreport['manifest_sha256'], 'PS1 manifest hash mismatch')
    require(sha(observed_raw) == psreport['observed_sha256'], 'PS1 observations hash mismatch')
    require(manifest['source_sha256'] == sha(exe), 'PS1 source binding mismatch')
    require(manifest['model_sha256'] == sha((ps1/'model.py').read_bytes()), 'PS1 model changed after fixture build')
    require(manifest['build_sha256'] == sha((ps1/'build_fixture.py').read_bytes()), 'PS1 builder changed after fixture build')
    retained = []
    for span in manifest['source_audit']['slices']:
        start, end = int(span['start'], 16), int(span['end_exclusive'], 16)
        a, z = start-0x80010000+0x800, end-0x80010000+0x800
        require(exe[a:z] == fixture[a:z], 'PS1 retained original slice changed')
        require(sha(exe[a:z]) == span['sha256'], 'PS1 retained source hash mismatch')
        retained.append({'name':span['name'], 'bytes':z-a, 'sha256':span['sha256']})
    code = candidate.generate()
    start = candidate.BASE-0x80010000+0x800
    require(fixture[start:start+len(code)] == code, 'Saved MIPS candidate differs from current generator')
    require(sha(code) == manifest['sfc_candidate']['sha256'], 'Candidate generated-code hash differs')
    require(sha((ps1/'sfc_candidate.py').read_bytes()) == manifest['sfc_candidate']['source_sha256'],
            'Candidate source changed since CPU run')
    summary = verifier.verify_observations(manifest, observed)
    cross = verifier.compare_bsnes(sfc/'final-runtime-results.json', manifest, observed)
    require(cross == psreport['cross_cpu'], 'Published cross-CPU evidence differs')
    for k, value in summary.items():
        require(psreport[k] == value, 'Published PS1 summary differs: '+k)
    # Independently resolve the bounded first-scenario class producer. The popup
    # masks six bits while the combat consumer indexes a whole byte, so the
    # source producer's range matters before using same-label consensus.
    tileset = rom[0x30002] & 15
    require(tileset == 2, 'Unreviewed first-scenario tileset')
    pointer = struct.unpack_from('<H', rom, 0x2faae+2*tileset)[0]
    require(pointer == 0xfb1c, 'Unreviewed class RLE source')
    offset = 0x28000 + pointer-0x8000
    start = offset; classes = []
    while len(classes) < 256:
        count, value = rom[offset:offset+2]; offset += 2
        count = count or 256
        classes.extend([value]*min(count, 256-len(classes)))
    require(max(classes) == 49 and all(v < 64 for v in classes), 'Class high-bit exclusion failed')
    space_classes = [i for i in range(64)
                     if struct.unpack_from('<H', rom, 0x372de+2*i)[0] == 0xf3b5]
    require(space_classes == [24, 36, 37, 38], 'Same-label candidate set changed')
    require(set(space_classes) <= set(classes), 'Space candidates absent from source tileset')
    require(all(rom[0x1e1b+2*i:0x1e1d+2*i] == bytes([100,100]) for i in space_classes),
            'Candidate coefficient agreement failed')
    replacements = list(rom[0xbdb0:0xbdb8])
    require(replacements == [20,33,21,21,22,22,0,0], 'Bounded class20 replacements changed')
    require(sha(rom_path.read_bytes()) == sha(rom) and sha(exe_path.read_bytes()) == sha(exe),
            'Owned source changed during audit')
    return {
        'schema_version':1,
        'audit_mode':'Read-only saved-evidence audit; no emulator execution or new binary files',
        'source_hashes':{'sfc':sha(rom), 'ps1':sha(exe)},
        'owned_sources_unchanged':True,
        'sfc':{'saved_wram_cases_verified':77, 'current_fixture_builder_reproduces_saved_binary':True,
               'normal_optimized_wram_identical':True, 'retained_spans_verified':len(spans),
               'fixture_sha256':sfc_report['fixture_sha256'], 'frontend_sha256':sfc_report['frontend_sha256'],
               'report_sha256':sha((sfc/'final-runtime-results.json').read_bytes())},
        'ps1':{**summary, 'retained_slices_verified':retained,
               'current_candidate_generator_matches_loaded_fixture':True,
               'fixture_sha256':manifest['fixture_sha256'],
               'report_sha256':sha((ps1/'final-runtime-results.json').read_bytes())},
        'cross_cpu':{'source_cpu_rows':cross['source_cpu_cases_matched'],
                     'distinct_final_input_projections':cross['distinct_final_input_projections'],
                     'only_outputs_compared':['damage', 'kill marker'],
                     'rng_translation_verified':False},
        'bounded_sfc_tile_consensus':{
            'first_scenario_tileset':tileset, 'rle_file_start':hex(start), 'rle_file_end_exclusive':hex(offset),
            'rle_sha256':sha(rom[start:offset]), 'decoded_class_count':len(classes),
            'decoded_class_minimum':min(classes), 'decoded_class_maximum':max(classes),
            'producer_high_bits_absent':True, 'class20_replacement_values':replacements,
            'same_label_classes':space_classes, 'hit_percent':100, 'damage_percent':100,
            'exact_sfc_class':None,
            'scope':'First-scenario metadata, original tileset2 RLE producer and reviewed class20 substitution only; no all-map or arbitrary raw-class claim'},
        'limits':['Saved observations and runtime instrumentation were reviewed; this audit does not add new CPU runs.',
                  'PS1 special helper bodies are replaced by explicit neutral adapters in the fixture.',
                  'Standalone MIPS candidate ABI is not a natural gameplay splice.',
                  'No map, deployment, save, source ROM/EXE, or real-game state was modified.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--project-root', type=Path, default=PROJECT,
                        help='Owned source root containing private/inputs')
    parser.add_argument('--boundary-root', type=Path, default=BOUNDARY,
                        help='Audited source/report packages')
    parser.add_argument('--fixture-root', type=Path, default=BOUNDARY,
                        help='Private saved fixture packages; read-only')
    args = parser.parse_args()
    require(not args.output.exists() and not args.output.is_symlink(), 'Output must be fresh')
    result = audit(args.project_root, args.boundary_root, args.fixture_root)
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'sfc_cases':result['sfc']['saved_wram_cases_verified'],
                      'ps1_cases':result['ps1']['ps1_case_count'],
                      'candidate_cases':result['ps1']['sfc_candidate_cases'],
                      'cross_cpu_projections':result['cross_cpu']['distinct_final_input_projections']}))
