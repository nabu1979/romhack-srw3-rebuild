#!/usr/bin/env python3
"""The existing fixed normal-control trial with an explicit future-voice opt-in."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,sys
H=Path(__file__).resolve().parent;R=H.parents[1]
OLD=R/'public/visual-skip-semantic-voice-v1/run_trial.py'
OLD_SHA='18a5dda1be0160d3a5e40721f94d160e9ce1f554d94f167d1f670e259e333f68'
BINARY_SHA='a16caebbb4ebfc7b4a7e5307d91c020b4b3ea7af355ffcfbdf077be58ddcce7e'
def main():
 if hashlib.sha256(OLD.read_bytes()).hexdigest()!=OLD_SHA:raise ValueError('base trial identity')
 off='--voice-omit-off' in sys.argv
 if off:sys.argv.remove('--voice-omit-off');os.environ.pop('PSX_SRW_SEMANTIC_VOICE_OMIT',None)
 else:os.environ['PSX_SRW_SEMANTIC_VOICE_OMIT']='fixture-v1'
 spec=importlib.util.spec_from_file_location('voice_omit_original_trial',OLD);trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial);trial.BINARY_SHA=BINARY_SHA
 run=Path(sys.argv[sys.argv.index('--run')+1]);square='--square' in sys.argv;error=None
 try:trial.main()
 except SystemExit as e:error=e
 if not (run/'result.json').exists():
  if error:raise error
  raise RuntimeError('base trial result missing')
 p=run/'result.json';result=json.loads(p.read_text());text=(run/'runtime.log').read_text(errors='replace')
 counts=[int(v) for v in re.findall(r'^\[srw-semantic-voice-omit\] omitted=(\d+)$',text,re.M)]
 expected=(len(counts)==1 and 0<counts[0]<=60) if square and not off else counts==[]
 result.update(voice_omission_opt_in=not off,voice_omission_counts=counts,voice_omission_expectation_pass=expected,
               existing_requests_discarded=False,audio_settings_changed=False,new_guest_logging=False)
 result['success']=result['success'] and expected
 p.write_text(json.dumps(result,indent=2)+'\n')
 print('voice-omit-result',json.dumps({'success':result['success'],'omitted_counts':counts,'exit_code':result['exit_code']}),flush=True)
 if not result['success']:raise SystemExit(1)
if __name__=='__main__':main()
