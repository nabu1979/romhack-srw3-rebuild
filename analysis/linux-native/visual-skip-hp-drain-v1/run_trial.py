#!/usr/bin/env python3
"""Same fixed normal controls, two host CPU endpoints and composed images.
Only the explicit drain opt-in differs. Temporary fresh output is required.
"""
from pathlib import Path
import hashlib,json,os,re,sys,types
H=Path(__file__).resolve().parent;R=H.parents[1]
OLD=R/'public/visual-skip-semantic-voice-v1/run_trial.py'
OLD_SHA='18a5dda1be0160d3a5e40721f94d160e9ce1f554d94f167d1f670e259e333f68'
BINARY_SHA='744611118cce94fb39566704e2a1eadc7ec1c5db93725fd64ec6349d15faa702'
def main():
 source=OLD.read_text()
 if hashlib.sha256(source.encode()).hexdigest()!=OLD_SHA:raise ValueError('original harness identity')
 if any(x in sys.argv for x in ['--voice-omit-off','--palette-off','--semantic-off']):raise ValueError('fixed semantic/voice/palette configuration required')
 off='--drain-off' in sys.argv
 if off:sys.argv.remove('--drain-off');os.environ.pop('PSX_SRW_SEMANTIC_HP_DRAIN',None)
 else:os.environ['PSX_SRW_SEMANTIC_HP_DRAIN']='fixture-v1'
 os.environ['PSX_SRW_SEMANTIC_VOICE_OMIT']='fixture-v1';os.environ['PSX_SRW_SEMANTIC_PALETTE4']='fixture-v1'
 anchor=' source=OLD.read_text()'
 replacement=anchor+'''\n source=replace(source,"if ROOT/'private' not in run.resolve().parents or run!=run.resolve() or run.exists():raise ValueError('absent separate private run required')","if run.parent!=Path('/tmp') or not run.name.startswith('srw-hp-drain-') or run!=run.resolve() or run.exists():raise ValueError('fresh direct temporary run required')")'''
 if source.count(anchor)!=1:raise ValueError('harness storage anchor')
 source=source.replace(anchor,replacement)
 trial=types.ModuleType('hp_drain_ordinary_trial');trial.__file__=str(OLD);exec(compile(source,str(OLD),'exec'),trial.__dict__);trial.BINARY_SHA=BINARY_SHA
 run=Path(sys.argv[sys.argv.index('--run')+1]);square='--square' in sys.argv;error=None
 try:trial.main()
 except SystemExit as e:error=e
 if not (run/'result.json').exists():
  if error:raise error
  raise RuntimeError('trial result missing')
 p=run/'result.json';r=json.loads(p.read_text());text=(run/'runtime.log').read_text(errors='replace')
 rows=[list(map(int,x))for x in re.findall(r'^\[srw-semantic-hp-drain\] added=(\d+) completed_sides=(\d+)$',text,re.M)]
 voice=[int(x)for x in re.findall(r'^\[srw-semantic-voice-omit\] omitted=(\d+)$',text,re.M)]
 palettes=len(re.findall(r'^\[srw-semantic-palette4\] installed=1$',text,re.M))
 valid=rows==([[40,2]]if square and not off else []) and palettes==(1 if square else 0) and ((len(voice)==1 and 0<voice[0]<=60)if square else not voice)
 r.update(hp_drain_opt_in=not off,hp_drain_rows=rows,hp_drain_expectation_pass=valid,voice_omission_counts=voice,palette4_installations=palettes,new_guest_logging=False,profile_clock_instrumentation=False)
 r['success']=r['success']and valid;p.write_text(json.dumps(r,indent=2)+'\n');print('hp-drain-result',json.dumps({'success':r['success'],'drain':rows,'voice':voice,'palette':palettes,'exit_code':r['exit_code']}),flush=True)
 if not r['success']:raise SystemExit(1)
if __name__=='__main__':main()
