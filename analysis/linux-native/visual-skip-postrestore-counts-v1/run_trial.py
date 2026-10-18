#!/usr/bin/env python3
"""One copied-state ordinary Square trial; three fixed terminal count fields."""
from pathlib import Path
import hashlib,types,os,json,re,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SOURCE=ROOT/'public/visual-skip-semantic-voice-v1/run_trial.py'
SOURCE_SHA='18a5dda1be0160d3a5e40721f94d160e9ce1f554d94f167d1f670e259e333f68'
BINARY_SHA='1049cc0fa57b62eccae2a40da86b4f2559fa4250de7ef986eb54eda68fdcddb2'
if __name__=='__main__':
 if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('frozen ordinary trial identity')
 os.environ['PSX_SRW_POSTRESTORE_COUNTS']='1'
 m=types.ModuleType('_postrestore_existing_trial');m.__file__=str(SOURCE)
 exec(compile(SOURCE.read_bytes(),str(SOURCE),'exec'),m.__dict__);m.BINARY_SHA=BINARY_SHA;m.main()
 run=Path(sys.argv[sys.argv.index('--run')+1]);rows=re.findall(r'^\[srw-postrestore-counts\] immediate=(\d+) pending=(\d+) completion=(\d+) valid=(\d+) incomplete=(\d+) capped=(\d+)$',(run/'runtime.log').read_text(),re.M)
 if len(rows)!=1:raise ValueError('exactly one fixed summary expected')
 summary=dict(zip(['immediate','pending','completion','valid','incomplete','capped'],map(int,rows[0])))
 if summary['valid']!=1 or summary['incomplete'] or summary['capped']:raise ValueError('classification incomplete/capped')
 p=run/'result.json';r=json.loads(p.read_text());r['postrestore_counts']=summary;p.write_text(json.dumps(r,indent=2)+'\n');print('fixed-counts',json.dumps(summary),flush=True)
