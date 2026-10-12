# SPDX-License-Identifier: MIT
"""Negative controls on completed private evidence, changed only in memory."""
import copy, hashlib, json, tempfile, unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import analyze
HERE=Path(__file__).resolve().parent

@contextmanager
def changed_trace(label, event_edit=None, visual_edit=None, run_edit=None, refresh_hash=True):
    root=HERE/'private'/label
    run=json.loads((root/'run.json').read_text())
    events=[json.loads(line) for line in (root/'events.jsonl').read_text().splitlines()]
    visual=(root/'visual.bin').read_bytes()
    if event_edit:event_edit(events)
    if visual_edit:visual=visual_edit(visual)
    eb=('\n'.join(json.dumps(e) for e in events)+'\n').encode()
    if refresh_hash:
        run['output_sha256']['events.jsonl']=hashlib.sha256(eb).hexdigest()
        run['output_sha256']['visual.bin']=hashlib.sha256(visual).hexdigest()
    if run_edit:run_edit(run)
    override={root/'events.jsonl':eb,root/'visual.bin':visual,root/'run.json':json.dumps(run).encode()}
    read_bytes=Path.read_bytes;read_text=Path.read_text
    def rb(p,*a,**k):return override[p] if p in override else read_bytes(p,*a,**k)
    def rt(p,*a,**k):return override[p].decode() if p in override else read_text(p,*a,**k)
    with patch.object(Path,'read_bytes',rb),patch.object(Path,'read_text',rt):yield

def renumber(events):
    for i,e in enumerate(events,1):e['seq']=i

def drop_kind(kind):
    def edit(e):e[:]=[x for x in e if x['kind']!=kind];renumber(e)
    return edit

@unittest.skipUnless((HERE/'private/original-natural/run.json').exists(),'private completed runtime required')
class AnalysisTests(unittest.TestCase):
    def test_completed_natural_pair(self):self.assertTrue(analyze.compare('original-natural','candidate-natural')['passed'])
    def test_output_hash_tamper_rejected(self):
        with changed_trace('original-natural',drop_kind('signal_read'),refresh_hash=False):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_missing_frame_even_with_updated_hash(self):
        def edit(e):e[:]=[x for x in e if not(x['kind']=='frame_state' and x['frame']==15)];renumber(e)
        with changed_trace('original-natural',edit):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_missing_visual_even_with_updated_hash(self):
        with changed_trace('original-natural',visual_edit=lambda v:v[2608:]):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_empty_visual_even_with_updated_hash(self):
        with changed_trace('original-natural',visual_edit=lambda v:b''):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_truncated_visual(self):
        with changed_trace('original-natural',visual_edit=lambda v:v[:-1]):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_tick_gap(self):
        def edit(e):next(x for x in e if x['kind']=='frame_state' and x['frame']==15)['tick']+=2
        with changed_trace('original-natural',edit):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_duplicate_cleanup(self):
        def edit(e):
            row=next(x for x in e if x['kind']=='task15_registration');i=e.index(row);e.insert(i,copy.deepcopy(row));renumber(e)
        with changed_trace('original-natural',edit):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_missing_signal_reader(self):
        with changed_trace('original-natural',drop_kind('signal_read')):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_false_termination(self):
        def edit(e):e.append(copy.deepcopy(e[-1]));renumber(e)
        with changed_trace('original-natural',edit):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_event_sequence_gap(self):
        def edit(e):e[10]['seq']+=1
        with changed_trace('original-natural',edit):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_observer_error(self):
        def edit(e):e[10]['kind']='observer_error'
        with changed_trace('original-natural',edit):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_missing_source_version(self):
        with changed_trace('original-natural',run_edit=lambda r:r['input_sha256'].__setitem__('observer','0'*64)):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_incorrect_patch_count(self):
        def edit(e):next(x for x in e if x['kind']=='patch_applied')['changed_bytes']=7
        with changed_trace('candidate-natural',edit):self.assertFalse(analyze.compare('original-natural','candidate-natural')['passed'])
    def test_wrong_mode(self):
        with changed_trace('candidate-natural',run_edit=lambda r:r.__setitem__('mode','original')):self.assertFalse(analyze.compare('original-natural','candidate-natural')['passed'])
    def test_missing_voice_request(self):
        def edit(e):e[:]=[x for x in e if not(x['kind']=='sound_enqueue' and x['command']==0x0d017a01)];renumber(e)
        with changed_trace('original-natural',edit):self.assertFalse(analyze.compare('original-natural','candidate-natural')['passed'])
    def test_wrong_case_sp(self):
        def edit(e):next(x for x in e if x['kind']=='case_return')['sp']+=4
        with changed_trace('original-natural',edit):self.assertFalse(analyze.compare('original-natural','candidate-natural')['passed'])
    def test_wrong_bgm_api(self):
        def edit(e):next(x for x in e if x['kind']=='sequence_play')['a0']+=1
        with changed_trace('original-natural',edit):self.assertFalse(analyze.compare('original-natural','candidate-natural')['passed'])
    def test_wrong_cleanup_caller(self):
        def edit(e):next(x for x in e if x['kind']=='task15_registration')['ra']+=4
        with changed_trace('original-natural',edit):self.assertFalse(analyze.compare('original-natural','candidate-natural')['passed'])
    def test_missing_case_returns(self):
        with changed_trace('original-natural',drop_kind('case_return')):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_missing_output_manifest_entry(self):
        with changed_trace('original-natural',run_edit=lambda r:r['output_sha256'].pop('visual.bin')):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_conflicting_duplicate_tick_bgm(self):
        def edit(e):
            rows=[x for x in e if x['kind']=='frame_state'];seen=set()
            for row in rows:
                if row['tick'] in seen:row['bgm']['bank']+=1;return
                seen.add(row['tick'])
            raise ValueError('Baseline has no duplicate tick to test')
        with changed_trace('original-natural',edit):
            with self.assertRaises(ValueError):analyze.read_run('original-natural')
    def test_result_symlink_and_existing_rejected(self):
        path=HERE/'results/negative-symlink.json'
        try:
            path.symlink_to(HERE/'contract.py')
            with self.assertRaises(ValueError):analyze.fresh_result_path(path.name)
        finally:path.unlink()
        with tempfile.NamedTemporaryFile(dir=HERE/'results',suffix='.json') as fixture:
            with self.assertRaises(ValueError):analyze.fresh_result_path(Path(fixture.name).name)
    def test_result_path_escape_rejected(self):
        with self.assertRaises(ValueError):analyze.fresh_result_path('../private/out.json')

if __name__=='__main__':unittest.main()
