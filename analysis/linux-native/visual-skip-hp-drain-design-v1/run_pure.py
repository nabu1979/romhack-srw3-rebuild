#!/usr/bin/env python3
"""Read pinned local original source; compile its untouched leaf privately.
Only synthetic test memory is used. No runtime/game process is started.
"""
import hashlib,json,re,subprocess,tempfile,os
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
src=R/'private/project/generated/SLPS_025.30_full_156.c'
assert sha(src)=='9ceb52d31f726d2eb72f96b6cf6d454dcdb23eebe9ed8a62ee53158de0f2e760'
boot=R/'private/project/disc/SLPS_025.30'
assert sha(boot)=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
s=src.read_text();start=s.index('void func_800D0B98(');end=s.index('\nvoid ',start+1);leaf=s[start:end]
assert 'Size: 536 bytes' in leaf and 'cpu->pc = _jt_800D0DA8; return;' in leaf
words={int(a,16):int(w,16) for a,w in re.findall(r'/\* (0x800D[0-9A-F]+): (0x[0-9A-F]+) \*/',leaf)}
b=boot.read_bytes()
for a,w in words.items():assert int.from_bytes(b[0x800+a-0x80010000:0x804+a-0x80010000],'little')==w
assert set(re.findall(r'cpu->gpr\[(\d+)\]\s*=',leaf))==set(map(str,range(2,8)))
assert not re.search(r'cpu->write_(?:word|byte)|psx_dispatch_call|CPS jal',leaf)
results=[]
with tempfile.TemporaryDirectory(prefix='srw-drain-pure-',dir='/tmp') as d:
 d=Path(d);(d/'original_leaf.inc').write_text(leaf)
 for mode,flags in [('o0',['-O0']),('o2',['-O2']),('sanitized',['-O1','-fsanitize=address,undefined','-fno-sanitize=shift-base','-fno-omit-frame-pointer','-no-pie'])]:
  cmd=['gcc','-std=c11',*flags,'-I'+str(d),str(H/'test_original.c'),'-o',str(d/mode)]
  subprocess.run(cmd,check=True);env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
  r=subprocess.run([str(d/mode)],capture_output=True,text=True,env=env)
  if r.returncode:raise RuntimeError(r.stderr)
  assert not r.stderr;r=json.loads(r.stdout);results.append({'mode':mode,'result':r});print(mode,json.dumps(r))
assert results[0]['result']==results[1]['result']==results[2]['result']
out={'schema':'srw-hp-drain-source-pure-v1','original_source_sha256':sha(src),'boot_sha256':sha(boot),'original_leaf_sha256':hashlib.sha256(leaf.encode()).hexdigest(),'instruction_comments_matched':len(words),'synthetic_memory_only':True,'runtime_modified':False,'cycle_and_irq_hooks':'all original sites retained; fake counting only, not cycle/IRQ timing proof','sanitizer_limitation':'shift-base disabled for original generated signed LUI expression; no new shift exception','modes':results,'authored':{p.name:sha(p) for p in [H/'run_pure.py',H/'test_original.c']}}
(H/'pure-validation.json').write_text(json.dumps(out,indent=2)+'\n')
