#!/usr/bin/env python3
"""Same fixed controls and voice omission; immutable palette choice differs."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,sys
H=Path(__file__).resolve().parent;R=H.parents[1]
OLD=R/'public/visual-skip-voice-omit-v1/run_trial.py'
OLD_SHA='b4fe5031206c8081185af934bc1de3f60c49dfbef5e1f38c4ab01970a7ba25ce'
BINARY_SHA='f532c37f9292f3342431de3e6b638f38f4c36c9e5d3536881f6d32c5c08a1494'
def main():
 if hashlib.sha256(OLD.read_bytes()).hexdigest()!=OLD_SHA:raise ValueError('voice trial identity')
 if '--voice-omit-off' in sys.argv or '--semantic-off' in sys.argv:raise ValueError('this comparison keeps voice omission and semantic skip enabled')
 off='--palette-off' in sys.argv
 if off:sys.argv.remove('--palette-off');os.environ.pop('PSX_SRW_SEMANTIC_PALETTE4',None)
 else:os.environ['PSX_SRW_SEMANTIC_PALETTE4']='fixture-v1'
 spec=importlib.util.spec_from_file_location('voice_palette_original_trial',OLD);trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial);trial.BINARY_SHA=BINARY_SHA
 run=Path(sys.argv[sys.argv.index('--run')+1]);square='--square' in sys.argv;error=None
 try:trial.main()
 except SystemExit as e:error=e
 if not (run/'result.json').exists():
  if error:raise error
  raise RuntimeError('base trial result missing')
 p=run/'result.json';r=json.loads(p.read_text());text=(run/'runtime.log').read_text(errors='replace')
 notices=re.findall(r'^\[srw-semantic-palette4\] installed=1$',text,re.M);count=len(notices);valid=count==(1 if square and not off else 0)
 r.update(palette4_opt_in=not off,palette4_installations=count,palette4_expectation_pass=valid);r['success']=r['success'] and valid
 p.write_text(json.dumps(r,indent=2)+'\n');print('voice-palette-result',json.dumps({'success':r['success'],'palette_installations':count,'exit_code':r['exit_code']}),flush=True)
 if not r['success']:raise SystemExit(1)
if __name__=='__main__':main()
