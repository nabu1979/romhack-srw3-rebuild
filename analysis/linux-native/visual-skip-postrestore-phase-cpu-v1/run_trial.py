#!/usr/bin/env python3
"""One copied-state ordinary Square trial; four fixed host CPU intervals and a five-read cap."""
from pathlib import Path
import hashlib,types,os,json,re,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SOURCE=ROOT/'public/visual-skip-semantic-voice-v1/run_trial.py'
SOURCE_SHA='18a5dda1be0160d3a5e40721f94d160e9ce1f554d94f167d1f670e259e333f68'
BINARY_SHA='cc3ece868e6ed40d4c9594008cfdba4b129809bf56e0ef11b52ff33ce6fe9d76'
if __name__=='__main__':
 if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('frozen ordinary trial identity')
 os.environ['PSX_SRW_POSTRESTORE_PHASE_CPU']='1'
 m=types.ModuleType('_postrestore_existing_trial');m.__file__=str(SOURCE)
 exec(compile(SOURCE.read_bytes(),str(SOURCE),'exec'),m.__dict__);m.BINARY_SHA=BINARY_SHA;m.main()
 run=Path(sys.argv[sys.argv.index('--run')+1]);rows=re.findall(r'^\[srw-postrestore-phase-cpu\] shutdown_ns=(\d+) map_setup_ns=(\d+) map_publish_ns=(\d+) post_map_cleanup_ns=(\d+) clocks=(\d+) valid=(\d+) incomplete=(\d+) error=(\d+)$',(run/'runtime.log').read_text(),re.M)
 if len(rows)!=1:raise ValueError('exactly one fixed summary expected')
 summary=dict(zip(['shutdown_ns','map_setup_ns','map_publish_ns','post_map_cleanup_ns','clocks','valid','incomplete','error'],map(int,rows[0])))
 if summary['valid']!=1 or summary['incomplete'] or summary['error'] or summary['clocks']!=5:raise ValueError('phase measurement incomplete/error')
 p=run/'result.json';r=json.loads(p.read_text());r['postrestore_phase_cpu']=summary;p.write_text(json.dumps(r,indent=2)+'\n');print('fixed-phase-cpu',json.dumps(summary),flush=True)
