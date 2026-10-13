#!/usr/bin/env python3
"""Independent bytes/state verifier. No emulation; no success-flag trust."""
import argparse,copy,hashlib,json,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x80010000;MARK=0x20000;PIXELS=list(range(0x1001,0x100b));WORDS=[0x10021001,0x10041003,0x10061005,0x10081007,0x100a1009]
EXPECTED={
'f0_owner_before':(0,0x3fff0,0x10004,True,None),'f8_owner_after':(8,0x40340,0x10004,True,None),'f16_ram_exact_end':(16,0x1ffff0,0x10004,True,None),
'f20_excess':(20,0x30000,0x10004,False,'fifo_excess'),'f18_fraction':(18,0x30000,0x10004,False,'fifo_alignment'),
'owner_left':(8,0x3fff8,0x10004,False,'protected_overlap'),'owner_right':(8,0x40338,0x10004,False,'protected_overlap'),'owner_inside':(8,0x40004,0x10004,False,'protected_overlap'),'owner_containment':(8,0x3fffc,0x10100,False,'protected_overlap'),'source_carrier':(8,0x50000,0x10004,False,'protected_overlap'),
'unknown':(8,0x30000,0x10004,False,'fifo_unknown_or_error'),'getter_error':(8,0x30000,0x10004,False,'fifo_unknown_or_error'),'stale':(8,0x30000,0x10004,False,'fifo_stale'),'changed':(8,0x30000,0x10004,False,'fifo_changed'),
'zero_hi':(8,0x30000,4,False,'zero_count'),'zero_lo':(8,0x30000,0x10000,False,'zero_count'),'count_overflow':(8,0x30000,0xffffffff,False,'count_overflow'),
'ram_wrap':(8,0x1ffff4,0x10004,False,'ram_wrap'),'raw_domain':(8,0x00800000,0x10004,False,'madr_domain'),'unaligned':(8,0x30001,0x10004,False,'madr_alignment'),'disabled_handle':(8,0x30000,0x10004,False,'disabled_handle'),'wrong_chcr':(8,0x30000,0x10004,False,'chcr_mode')}
for f in(0,8,16,20):EXPECTED['consume_f'+str(f)]=(f,0x30000,0x10004,True,None)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
def load(root):
 b={'summary':read(root/'summary.json'),'before':read(root/'protected-before.json'),'after':read(root/'protected-after.json'),'cases':{}}
 for name in EXPECTED:
  p=root/name
  if not p.is_dir():continue
  c={'result':read(p/'result.json'),'input':read(p/'input.json'),'process':read(p/'process.json'),'command':read(p/'command.json'),'mips':(p/'self-authored-mips.bin').read_bytes()}
  for f in p.glob('*.fullram'):c[f.name]=f.read_bytes()
  for f in p.glob('*.vram'):c[f.name]=f.read_bytes()
  b['cases'][name]=c
 return b
def ordered(d):return[d[str(i)]for i in range(1,len(d)+1)]
def fifo(x,f):need(x=={'ok':True,'value':f},'native FIFO value not exact '+str(f))
def validate(b,complete=True,sources=True):
 s=b['summary'];need(s['protected_unchanged']and b['before']==b['after']and len(b['before'])>=1411,'protected hashes')
 need(s['game_instruction_runs']==0 and s['no_game_media_opened'],'scope')
 if sources:
  for name,h in s['source_sha256'].items():need(sha((HERE/name).read_bytes())==h,'source drift '+name)
 if complete:need(set(b['cases'])==set(EXPECTED),'incomplete fixture set')
 kind=s['build']['kind'];need(kind in('original','control','getter'),'build kind')
 if kind!='original':need(s['build']['root_review_approved']and s['build']['purpose']=='self_authored_no_disc_fixtures','root review absent')
 for name,c in b['cases'].items():
  e=c['result'];cfg=c['input'];f,target,bcr,allow,reason=EXPECTED[name];p=c['process'];argv=c['command']['argv']
  need(c['command']['build']==s['build'],'build identity '+name);need(p['returncode']==0 and not p['timeout'],'process '+name)
  need(p['mips_sha256']==sha(c['mips']),'MIPS hash '+name)
  need('-run'not in argv and '-iso'not in argv and c['command']['launch_paused'],'unsafe launch '+name)
  need(all(x in argv for x in('-interpreter','-debugger','-2mb','-softgpu','-no-fastboot','-no-pcdrv','-no-webserver','-no-gdb','-noupdate')),'settings argv '+name)
  need((cfg['fifo_bytes'],cfg['target'],cfg['bcr'],cfg['expected_allow'])==(f,target,bcr,allow),'case contract '+name)
  need(e['initial']['pc']==0xbfc00000 and e['initial']['cycles']==0,'boot executed '+name)
  need(e['probe_before']==e['probe_after'],'getter changed CPU/hardware '+name)
  need(e['probe_before']['pc']==cfg['probe_pc'],'probe stop PC '+name)
  need(e['live_status_before']==e['live_status_after'],'live status changed '+name)
  need(bool(e['live_status_before']&0x08000000)==bool(f),'live nonempty status '+name)
  need(e['probe_before']['gpr']['20']==e['live_status_before'],'GPUSTAT prior LW '+name)
  expected_ram=bytearray(b'\xa5'*0x200000);expected_ram[MARK:MARK+4]=bytes(4);expected_ram[0x10000:0x10000+len(c['mips'])]=c['mips'];expected_ram=bytes(expected_ram)
  need(c['probe-before.fullram']==c['probe-after.fullram']==expected_ram,'probe full RAM '+name)
  expected_vram=struct.pack('<10H',*PIXELS)+bytes(1048576-20)
  for phase in('probe-before','probe-after','stop','after'):need(c[phase+'.vram']==expected_vram,'VRAM mutation '+name)
  need(e['stop_state']==e['after'],'state progressed after pause '+name)
  need(c['stop.fullram']==c['after.fullram'],'RAM progressed after pause '+name)
  need(e['primary_handles_enabled']and e['guard_enabled']==(name!='disabled_handle'),'breakpoint handles '+name)
  need(e['after']['marker']==0,'post-stop marker '+name)
  need(not e.get('gate_expectation_mismatch'),'fixture safety fuse hit '+name)
  # Decode straight-line setup independently, to verify GP0 commands and register setup.
  rr=[0]*32;gp0=[];gp1=[];dma=[]
  for off in range(0,len(c['mips']),4):
   w=struct.unpack_from('<I',c['mips'],off)[0];op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;im=w&65535
   if op==15:rr[rt]=im<<16
   elif op==13:rr[rt]=rr[rs]|im
   elif op==43:
    a=(rr[rs]+(im if im<32768 else im-65536))&0xffffffff
    if a==0x1f801810:gp0.append(rr[rt])
    elif a==0x1f801814:gp1.append(rr[rt])
    elif a in(0x1f8010a0,0x1f8010a4,0x1f8010a8,0x1f8010f0):dma.append((BASE+off,a,rr[rt]))
    else:need(a==0x80000000+MARK and BASE+off>cfg['end_pc'],'unexpected self-authored store '+name)
  need(gp0==[0xa0000000,0,0x1000a]+WORDS+([0xc0000000,0,0x10000+f//2]if f else []),'GP0 command stream '+name)
  need(gp1==[0x10000003],'m_dataRet deterministic fill '+name)
  vals=ordered(e['getter_values']);need(len(vals)==(64 if kind=='getter'else 0),'getter repeat count '+name)
  for val in vals:fifo(val,f)
  if name.startswith('consume_'):
   need(not dma and e['stop']=='end'and e['after']['pc']==cfg['end_pc'],'consume stopping position '+name)
   need(c['after.fullram']==expected_ram,'CPU consumption changed RAM '+name)
   reads=ordered(e['reads']);need([r['word']for r in reads]==WORDS[:f//4]+[0,0],'FIFO order/content/fill '+name)
   need([r['pc']for r in reads]==cfg['read_points'],'consume read positions '+name)
   for i,r in enumerate(reads):
    if kind=='getter':fifo(r['fifo'],max(0,f-(i+1)*4))
   need(not e['native_dma_writes'],'consume DMA appeared '+name)
   if kind=='getter':fifo(e['after_fifo'],0)
  else:
   need(len(dma)==4 and [x[1]for x in dma]==[0x1f8010a0,0x1f8010a4,0x1f8010f0,0x1f8010a8],'DMA setup '+name)
   need(dma[-1][0]==cfg['start_pc']and cfg['end_pc']==cfg['start_pc']+4,'starting SW position '+name)
   need(e['pre']['pc']==cfg['start_pc']and e['pre']['chcr']==0,'prehook missed SW '+name)
   need(e['pre']['madr']==target and e['pre']['bcr']==bcr and e['pre']['dpcr']==0x800,'prehook setup '+name)
   need(c['pre.fullram']==expected_ram and c['pre.vram']==expected_vram,'prehook RAM/VRAM '+name)
   need(e['allowed']==allow,'gate decision '+name)
   if kind=='getter':fifo(e['natural_fifo'],f);fifo(e['natural_fifo_confirm'],f);need(e['fifo_source']=='native_readonly_getter','FIFO provenance '+name)
   else:need(e['fifo_source']=='fixture_expected_only','control fixture provenance '+name)
   if allow:
    need(e['stop']=='end'and e['after']['pc']==cfg['start_pc']+4,'DMA stop position '+name)
    want=bytearray(expected_ram);payload=struct.pack('<'+str(f//4)+'I',*WORDS[:f//4])+bytes(16-f);want[target:target+16]=payload
    need(c['after.fullram']==bytes(want),'DMA exact full RAM extent/content '+name)
    need(ordered(e['native_dma_writes'])==[{'address':target,'width':16,'cause':'DMA channel 2 write','pc':cfg['start_pc']+4}],'native DMA range '+name)
    if kind=='getter':fifo(e['stop_fifo'],0);fifo(e['after_fifo'],0)
   else:
    need(e['decision']==reason and e['stop']=='pre_sw','rejection reason/position '+name)
    need(e['pre']==e['stop_state']==e['after'],'negative progressed CPU/CHCR '+name)
    need(c['after.fullram']==expected_ram and not e['native_dma_writes'],'negative DMA ran '+name)
    if kind=='getter':fifo(e['stop_fifo'],f);fifo(e['after_fifo'],f)
 if 'f8_owner_after'in b['cases']and'f20_excess'in b['cases']:
  need(b['cases']['f8_owner_after']['result']['live_status_before']==b['cases']['f20_excess']['result']['live_status_before'],'status same for distinct nonempty F')
 return {'passed':True,'build_kind':kind,'cases':len(b['cases']),'natural_fifo_sizes':[0,8,16,18,20],'getter_calls_per_probe':64 if kind=='getter'else 0,'protected_entries':len(b['before']),'game_runs':0,'artificial_fault_cases':['unknown','getter_error','stale','changed'],'dangerous_dma_runs':0}
def negatives(b):
 n=[]
 def test(name,fn):
  q=copy.deepcopy(b);fn(q)
  try:validate(q)
  except(ValueError,KeyError):n.append(name);return
  raise ValueError('corrupt evidence accepted '+name)
 def c(q,name='f8_owner_after'):return q['cases'][name]
 test('protected_hash',lambda q:q['after'].__setitem__(next(iter(q['after'])),'0'*64))
 test('probe_register',lambda q:c(q)['result']['probe_after'].__setitem__('pc',0))
 test('probe_RAM',lambda q:c(q).__setitem__('probe-after.fullram',bytes(2097152)))
 test('probe_VRAM',lambda q:c(q).__setitem__('probe-after.vram',bytes(1048576)))
 test('live_status',lambda q:c(q)['result'].__setitem__('live_status_after',0))
 test('DMA_wrong_bytes',lambda q:c(q).__setitem__('after.fullram',c(q)['pre.fullram']))
 test('sentinel_outside',lambda q:c(q).__setitem__('after.fullram',b'\0'+c(q)['after.fullram'][1:]))
 test('stop_marker',lambda q:c(q)['result']['after'].__setitem__('marker',1))
 test('negative_CHCR',lambda q:c(q,'f20_excess')['result']['after'].__setitem__('chcr',0x01000200))
 test('negative_cycles',lambda q:c(q,'f20_excess')['result']['after'].__setitem__('cycles',999))
 test('negative_PC',lambda q:c(q,'f20_excess')['result']['after'].__setitem__('pc',0))
 test('negative_RAM',lambda q:c(q,'f20_excess').__setitem__('after.fullram',bytes(2097152)))
 test('ordered_read_corrupt',lambda q:c(q,'consume_f20')['result']['reads']['2'].__setitem__('word',0))
 test('disabled_primary',lambda q:c(q)['result'].__setitem__('primary_handles_enabled',False))
 test('case_config_changed',lambda q:c(q)['input'].__setitem__('fifo_bytes',16))
 test('MIPS_drift',lambda q:c(q).__setitem__('mips',bytes(len(c(q)['mips']))))
 if b['summary']['build']['kind']=='getter':
  test('getter_value',lambda q:c(q)['result']['getter_values']['1'].__setitem__('value',4))
  test('getter_residual',lambda q:c(q,'consume_f20')['result']['reads']['1']['fifo'].__setitem__('value',20))
 return {'all_rejected':True,'cases':len(n),'tests':n}
def compare(a,b):
 need(set(a['cases'])==set(b['cases']),'comparison cases')
 for name,ca in a['cases'].items():
  cb=b['cases'][name];need(ca['mips']==cb['mips'],'code differs '+name)
  for file in('probe-before.fullram','probe-after.fullram','after.fullram','after.vram'):need(ca[file]==cb[file],'cross-build bytes differ '+name+' '+file)
  for field in('probe_before','probe_after','stop_state','after','live_status_before','live_status_after'):need(ca['result'][field]==cb['result'][field],'cross-build state differs '+name+' '+field)
  need([r['word']for r in ordered(ca['result']['reads'])]==[r['word']for r in ordered(cb['result']['reads'])],'cross-build FIFO consumption '+name)
 return {'passed':True,'cases':len(a['cases']),'left':a['summary']['build']['kind'],'right':b['summary']['build']['kind'],'all_RAM_VRAM_GPR_CP0_PC_cycles_status_and_GP0_words_equal':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--negative-tests',action='store_true');p.add_argument('--partial',action='store_true');p.add_argument('--compare');a=p.parse_args();b=load(Path(a.root));r=validate(b,not a.partial)
 if a.negative_tests:r['negative_tests']=negatives(b)
 if a.compare:
  other=load(Path(a.compare));validate(other);r['comparison']=compare(other,b)
 print(json.dumps(r,indent=2,sort_keys=True))
