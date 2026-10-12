# SPDX-License-Identifier: MIT
"""Build numerical/hash-only evidence from the bounded completed private runs."""
import hashlib, json, re
from pathlib import Path
from analyze import compare, fresh_result_path
from contract import require, sha
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
CASES=('natural','start-early','circle-middle','circle-held','start-late')

def file_sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def collect():
    pairs={case:compare('original-'+case,'candidate-'+case) for case in CASES}
    require(all(p['passed'] for p in pairs.values()),'One or more runtime acceptance checks failed')
    versions={'source-versions/'+name:file_sha(HERE/'source-versions'/name) for name in ('observe-v0-bootstrap.lua','observe-v1-natural.lua','run-v1-natural.py')}
    versions.update({name:file_sha(HERE/name) for name in ('contract.py','run_probe.py','observe.lua')})
    labels=['bootstrap']+[prefix+'-'+case for case in CASES for prefix in ('original','candidate')]
    runs=[]
    for label in labels:
        p=HERE/'private'/label;run=json.loads((p/'run.json').read_text())
        require(run['returncode']==0 and not run['timed_out'] and run['inputs_unchanged'],'Run completion/integrity')
        for kind in ('observer','runner','contract'):
            require(run['input_sha256'][kind] in versions.values(),'Archived run source missing')
        for name,digest in run['output_sha256'].items():
            require(Path(name).name==name and file_sha(p/name)==digest,'Private output integrity')
        runs.append({k:run[k] for k in ('label','mode','returncode','timed_out','wall_seconds','input_sha256','inputs_unchanged','actions','frames_bound','redux_commit')}|{
            'action_basis':run.get('action_basis','frame'),
            'run_record_sha256':file_sha(p/'run.json'),
            'events_sha256':file_sha(p/'events.jsonl'),
            'final_pixels_sha256':file_sha(p/'final.pixels'),
            'visual_stream_sha256':file_sha(p/'visual.bin')})
    boot=HERE/'private/bootstrap';events=[json.loads(l) for l in (boot/'events.jsonl').read_text().splitlines()]
    entry=[e for e in events if e['kind']=='entry_snapshot']
    require(len(entry)==1 and entry[0]['voice_requests']==0 and entry[0]['pad_pressed']==entry[0]['pad_held']==0,'Clean pre-first-voice snapshot')
    input_paths={'exe':ROOT/'private/inputs/ps1-extracted/boot.exe','sce':ROOT/'private/inputs/ps1-extracted/3_SCE.BIN',
       'disc':ROOT/'private/inputs/disc/srw3.bin','cue':ROOT/'private/inputs/disc/srw3.cue',
       'bios':ROOT/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin',
       'app':ROOT/'private/tools/redux/squashfs-root/AppRun',
       'card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd','card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd'}
    actual={k:file_sha(p) for k,p in input_paths.items()}
    require(all(all(r['input_sha256'][k]==v for k,v in actual.items()) for r in runs),'Protected inputs differ at final verification')
    frozen={}
    for name in ('initial-inspection','initial-review'):
        directory=HERE.parent/name;manifest=json.loads((directory/'SHA256SUMS.json').read_text())
        require(all(file_sha(directory/n)==h for n,h in manifest.items()),'Frozen initial evidence changed')
        frozen[name]={'manifest_sha256':file_sha(directory/'SHA256SUMS.json'),'members_checked':len(manifest)}
    tests={}
    for mode in ('normal','optimized'):
        data=(HERE/'results'/('host-all-'+mode+'.txt')).read_text()
        require(re.search(r'Ran 42 tests in [\d.]+s\n\nOK\s*$',data),'Host test result missing/failed')
        tests[mode]={'tests':42,'passed':True,'log_sha256':sha(data.encode())}
    return {'status':'PASS_WITH_LIMITS','scope':'SLPS02530 new-game opening world-situation telop only; six-byte runtime redirect; reuse existing skip; no fast-forward implementation',
      'emulator_runs':11,'paired_cases':pairs,'runs':runs,'archived_source_versions':versions,
      'entry_snapshot':{k:entry[0][k] for k in ('frame','tick','voice_requests','pad_pressed','pad_held','bgm')}|{'snapshot_sha256':file_sha(boot/'entry.snapshot')},
      'protected_inputs_final_sha256':actual,'frozen_initial_evidence':frozen,'host_tests':tests,
      'observed_button_masks':{'START':'0x0800','CIRCLE':'0x0020','condition':'(pressed_or_repeat & 0x0820) != 0; second-pad OR is conditional on state+0xA7 bit0x40, not exercised here'},
      'patch_bytes':6,'naturally_requested_clips':[1,2,3,4,5],'sixth_case':'Static identity/redirect/VM model validated; no natural signal6 in this run',
      'claims_and_limits':[
        '5,495 unique task15 ticks have identical complete 0xA2C-byte visual-state structures in the natural pair; not every rendered pixel nor full text visually read.',
        'At case-return boundaries VM argument pointer/depth and CPU SP/RA match; active VM stack contents were not directly sampled.',
        'Original and candidate BGM-specific bank/control/handles/volumes and recorded API/command order match; omitted XA was not auditioned for mixed music.',
        'Original natural/middle/late runs take two extra Vsyncs. Missing display updates coincide with XA/CD activity; causal explanation remains an inference.',
        'First episode-introduction final pixels match the independently viewed first Bright conversation; the screen itself remains private.',
        'Only bounded natural/skip/held-input cases were tested. Second pad, unusual reset chord0x090F, every input timing and other scenes were not tested.',
        'No original ROM/EXE/BIOS/user save changed; no ROM patch/disc/snapshot/pixels/audio are included in the public allowlist.']}

if __name__=='__main__':
    data=collect();output=fresh_result_path('runtime-validation.json')
    with output.open('x') as f:f.write(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'status':data['status'],'runs':data['emulator_runs'],'pairs':len(data['paired_cases']),'tests_each_mode':42},indent=2))
