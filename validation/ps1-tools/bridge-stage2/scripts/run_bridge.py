# SPDX-License-Identifier: MIT
import json,os,pathlib,resource,subprocess,time,shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]; SHARED=ROOT.parent
GH=pathlib.Path(os.environ['GHIDRA_HOME']).resolve(); JDK=pathlib.Path(os.environ['JAVA_HOME']).resolve()
for d in ['results','logs','runtime','runtime/home','runtime/config','runtime/cache','projects']: (ROOT/d).mkdir(exist_ok=True)
markers=['rmi-address.txt','gdb-redux-paused.json','gdb-done.json','trace-readback.json','trace-readback-done','saved-trace-validation.json']
if any((ROOT/'results'/m).exists() for m in markers):raise RuntimeError('Use a fresh results directory or explicitly archive the previous attempt first.')
ENV={**os.environ,'HOME':str(ROOT/'runtime/home'),'XDG_CONFIG_HOME':str(ROOT/'runtime/config'),'XDG_CACHE_HOME':str(ROOT/'runtime/cache'),'JAVA_HOME':str(JDK),'GHIDRA_HEADLESS_MAXMEM':'384m','JAVA_TOOL_OPTIONS':f'-Xmx384m -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=64m -XX:ActiveProcessorCount=1 -Duser.home={ROOT}/runtime/home','MALLOC_ARENA_MAX':'2','PS1_GDB_PROBE_ROOT':str(ROOT),'PYTHONPATH':':'.join([str(GH/'Ghidra/Debug/Debugger-agent-gdb/pypkg/src'),str(GH/'Ghidra/Debug/Debugger-rmi-trace/pypkg/src'),str(ROOT/'python-deps'),str(ROOT/'scripts')])}
def limits():
 os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
processes=[];logs=[];metrics={};start=time.monotonic()
def launch(name,args,cwd):
 out=open(ROOT/f'logs/{name}.log','w');logs.append(out)
 p=subprocess.Popen(args,cwd=cwd,env=ENV,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,preexec_fn=limits);processes.append((name,p));return p
def waitfile(path,p,timeout):
 end=time.monotonic()+timeout
 while not path.exists() and p.poll() is None and time.monotonic()<end:time.sleep(.2)
 if not path.exists():raise RuntimeError(f'No {path.name}; process={p.poll()}')
try:
 h=launch('ghidra',[str(GH/'support/analyzeHeadless'),str(ROOT/'projects'),'BridgeLive','-scriptPath',str(ROOT/'scripts'),'-preScript','BridgeTraceProbe.java',str(ROOT)],ROOT/'runtime')
 waitfile(ROOT/'results/rmi-address.txt',h,80)
 app=SHARED/'redux/squashfs-root'; port=33693
 shutil.copyfile(SHARED/'disc-stage2/scripts/redux_gdb_pause.lua',ROOT/'scripts/redux_gdb_pause.lua')
 r=launch('redux',[str(app/'AppRun'),'-cli','-interpreter','-debugger','-gdb','-gdb-port',str(port),'-no-webserver','-noupdate','-softgpu','-portable',str(ROOT/'runtime'),'-bios',str(app/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec',f"dofile('{ROOT}/scripts/redux_gdb_pause.lua')",'-exe',str(SHARED/'fixtures/cpu-delay.exe'),'-run'],ROOT/'runtime')
 waitfile(ROOT/'results/gdb-redux-paused.json',r,35)
 addr=(ROOT/'results/rmi-address.txt').read_text().strip()
 commands=f'''set pagination off
set confirm off
set debuginfod enabled off
set remotetimeout 3
set architecture mips:3000
set endian little
python import ghidragdb
 target remote 127.0.0.1:{port}
ghidra trace connect {addr}
ghidra trace start ps1-fixture-live
python
import gdb,json,pathlib,time,traceback
from ghidragdb import commands as c
root=pathlib.Path({str(ROOT)!r})
result={{'steps':[]}}
def step(name,cmd):
 try:
  text=gdb.execute(cmd,to_string=True); result['steps'].append({{'step':name,'ok':True,'output':text}});print(name,text)
 except Exception as e:
  result['steps'].append({{'step':name,'ok':False,'error':repr(e)}});print(name,repr(e))
step('sync_enable','ghidra trace sync-enable')
step('sync_initial_stopped','ghidra trace sync-synth-stopped')
step('tx_start','ghidra trace tx-start basic-register-ram-read')
step('put_inferiors','ghidra trace put-inferiors')
step('put_threads','ghidra trace put-threads')
step('put_frames','ghidra trace put-frames')
step('put_registers','ghidra trace putreg general')
for address in [0x80010e00,0xffffffff80010e00,0x10e00]:
 try:
  b=bytes(gdb.selected_inferior().read_memory(address,32));result['steps'].append({{'step':'python_read_memory_'+hex(address),'ok':True,'hex':b.hex()}})
 except Exception as e:result['steps'].append({{'step':'python_read_memory_'+hex(address),'ok':False,'error':repr(e)}})
step('put_ram_virtual','python c.putmem(0x80010e00, 32, pages=False)')
step('put_ram_physical','python c.putmem(0x10e00, 32, pages=False)')
try:
 from ps1_gdb_adapter import record_kseg0_ram
 adapted=record_kseg0_ram(0x80010e00,32);result['steps'].append({{'step':'adapted_kseg0_ram','ok':True,'details':adapted}})
except Exception as e:result['steps'].append({{'step':'adapted_kseg0_ram','ok':False,'error':repr(e)}})
step('tx_commit','ghidra trace tx-commit')
step('trace_save','ghidra trace save')
root.joinpath('results/gdb-done.json').write_text(json.dumps(result,indent=2)+'\\n')
end
python
end=time.monotonic()+15
while not root.joinpath('results/trace-readback-done').exists() and time.monotonic()<end:time.sleep(.1)
end
ghidra trace disconnect
disconnect
quit
'''
 (ROOT/'scripts/bridge.gdb').write_text(commands)
 g=launch('gdb',[str(SHARED/'disc-stage2/scripts/gdb-multiarch'),'-nx','-batch','-x',str(ROOT/'scripts/bridge.gdb')],ROOT/'runtime')
 g.wait(timeout=50);h.wait(timeout=15)
 metrics.update(gdb_returncode=g.returncode,ghidra_returncode=h.returncode)
 if not (ROOT/'results/trace-readback-done').exists():raise RuntimeError('Ghidra did not produce a fresh successful trace readback marker.')
except Exception as e:metrics['error']=repr(e)
finally:
 for name,p in processes:
  if p.poll() is None:
   p.terminate()
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:p.kill();p.wait()
  metrics[name+'_final_returncode']=p.returncode
  if p.stdin:p.stdin.close()
 for f in logs:f.close()
metrics.update(wall_seconds=time.monotonic()-start,max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
(ROOT/'results/run-metrics.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
