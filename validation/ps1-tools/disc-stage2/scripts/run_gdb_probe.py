# SPDX-License-Identifier: MIT
"""Bounded PCSX-Redux/GDB loopback read test. Never retries denied socket operations."""
import json,os,pathlib,resource,subprocess,time
ROOT=pathlib.Path(__file__).resolve().parents[1]; SHARED=ROOT.parent
APP=SHARED/'redux/squashfs-root'; STATE=ROOT/'gdb-runtime'
for d in [STATE,STATE/'home',STATE/'config']:d.mkdir(exist_ok=True)
PAUSED=ROOT/'results/gdb-redux-paused.json'
if PAUSED.exists():raise RuntimeError('Refusing to overwrite existing paused marker; use a fresh run directory or archive it explicitly.')
PORT=33691
env={**os.environ,'HOME':str(STATE/'home'),'XDG_CONFIG_HOME':str(STATE/'config'),'PS1_GDB_PROBE_ROOT':str(ROOT),'MALLOC_ARENA_MAX':'2'}
args=[str(APP/'AppRun'),'-cli','-interpreter','-debugger','-gdb','-gdb-port',str(PORT),'-no-webserver','-noupdate','-softgpu','-portable',str(STATE),'-bios',str(APP/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec',f"dofile('{ROOT}/scripts/redux_gdb_pause.lua')",'-exe',str(SHARED/'fixtures/cpu-delay.exe'),'-run']
gdb_commands=f'''set pagination off
set confirm off
set debuginfod enabled off
set remotetimeout 3
set architecture mips:3000
set endian little
target remote 127.0.0.1:{PORT}
info registers pc s0 a0 v0 t0 ra
x/8wx 0x80010e00
python
import gdb,json,re
ram_text=gdb.execute('x/8wx 0x80010e00',to_string=True)
words=[int(word,16) for line in ram_text.splitlines() for word in re.findall(r'0x[0-9a-fA-F]+',line.split(':',1)[1])]
assert len(words)==8,ram_text
regs={{name:int(gdb.parse_and_eval('$'+name)) & 0xffffffff for name in ['pc','s0','a0','v0','t0','ra']}}
expected=json.load(open({str(SHARED/'fixtures/cpu-delay.json')!r}))['expected_words_no_irq']
record={{'registers':regs,'ram_address':0x80010e00,'words':words,'expected_words':expected,'words_match':words==expected,'pc_match':regs['pc']==0x8001008c,'scope':'read-only GDB remote after OpenBIOS boot and original fixture completion'}}
open({str(ROOT/'results/gdb-remote-reads.json')!r},'w').write(json.dumps(record,indent=2)+'\\n')
print('GDB_REMOTE_READS',json.dumps(record))
end
disconnect
quit
'''
(ROOT/'scripts/gdb-read-fixture.gdb').write_text(gdb_commands)
def limits():
 os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
start=time.monotonic();result={'redux_argv':args,'port':PORT,'socket_denial_retried':False,'fixture_source':'self-authored CPU-delay PS-X EXE','network_destination':f'127.0.0.1:{PORT}'}
with (ROOT/'logs/gdb-redux.log').open('w') as log:
 p=subprocess.Popen(args,cwd=STATE,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
 try:
  end=time.monotonic()+40
  while time.monotonic()<end and p.poll() is None and not PAUSED.exists():
   time.sleep(.2)
  result['fixture_paused']=PAUSED.exists();result['redux_status_before_gdb']=p.poll()
  if PAUSED.exists() and p.poll() is None:
   result['lua_snapshot']=json.loads(PAUSED.read_text())
   ga=[str(ROOT/'scripts/gdb-multiarch'),'-nx','-batch','-x',str(ROOT/'scripts/gdb-read-fixture.gdb')]
   result['gdb_argv']=ga
   try:
    g=subprocess.run(ga,cwd=STATE,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=20)
    result['gdb_returncode']=g.returncode;(ROOT/'logs/gdb-remote.log').write_bytes(g.stdout)
   except subprocess.TimeoutExpired as e:
    result['gdb_timeout_seconds']=20;(ROOT/'logs/gdb-remote.log').write_bytes(e.stdout or b'')
  else:result['blocker']='Redux exited or did not reach the completed fixture within 40 seconds.'
 finally:
  if p.poll() is None:
   p.terminate()
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:p.kill();p.wait()
  p.stdin.close();result['redux_final_returncode']=p.returncode;result['redux_stopped_by_runner']=True
result['wall_seconds']=time.monotonic()-start
result['max_child_rss_kib']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
readfile=ROOT/'results/gdb-remote-reads.json'
result['read_success']=readfile.exists()
logs=(ROOT/'logs/gdb-redux.log').read_text(errors='replace')+(ROOT/'logs/gdb-remote.log').read_text(errors='replace') if (ROOT/'logs/gdb-remote.log').exists() else (ROOT/'logs/gdb-redux.log').read_text(errors='replace')
result['permission_error_reported']=('EPERM' in logs or 'Operation not permitted' in logs)
if result['permission_error_reported']:result['blocker']='Socket/bind/connect reported EPERM or Operation not permitted; no permissions or alternate-transport workaround attempted.'
(ROOT/'results/gdb-connect-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
