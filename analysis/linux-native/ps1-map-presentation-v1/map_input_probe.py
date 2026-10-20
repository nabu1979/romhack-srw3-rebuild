#!/usr/bin/env python3
"""Resume a completed private trial; inspect ordinary directional pad response."""
from pathlib import Path
import argparse,json,sys,time,subprocess,shutil
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'public/recovery-build-20261019'))
from control import query
p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('state',type=Path);p.add_argument('run',type=Path);p.add_argument('--port',type=int,default=4462);a=p.parse_args()
binary,state,run=a.binary.resolve(),a.state.resolve(),a.run.resolve()
if any(ROOT/'private' not in x.parents for x in [binary,state,run]) or run.exists():raise ValueError('private existing input/fresh run only')
child=subprocess.Popen([sys.executable,str(ROOT/'public/recovery-build-20261019/launch_trial.py'),str(binary),str(run),'--port',str(a.port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
print(child.stdout.readline().strip(),flush=True);receipts=[]
try:
 d=run/'saves/openbios';d.mkdir(exist_ok=True);shutil.copy2(state,d/'state_8013C000_slot10.pst')
 for _ in range(30):
  try:r=query(a.port,'savestate',{'op':'load','slot':10});receipts.append(r);break
  except (OSError,RuntimeError):time.sleep(1)
 else:raise RuntimeError('server unavailable')
 assert r.get('ok')
 for i in range(4):
  time.sleep(5);receipts.append(query(a.port,'screenshot_file',{'path':str(run/f'continue-{i}.png')}))
 for name,buttons in [('right',0xffdf),('left',0xff7f)]:
  receipts.append(query(a.port,'press',{'buttons':buttons,'frames':1}));time.sleep(2)
  receipts.append(query(a.port,'screenshot_file',{'path':str(run/f'after-{name}.png')}))
 receipts.append(query(a.port,'savestate',{'op':'save','slot':11}));time.sleep(1);receipts.append(query(a.port,'savestate_status',{}))
finally:
 (run/'input-probe-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
 try:child.stdin.write('{"command":"quit","arguments":{}}\n');child.stdin.flush()
 except BrokenPipeError:pass
 try:out=child.communicate(timeout=20)[0]
 except subprocess.TimeoutExpired:child.terminate();out=child.communicate(timeout=10)[0]
 print(out,flush=True)
