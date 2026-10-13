#!/usr/bin/env python3
"""Offline independent checks of captured API fixture evidence; no emulator writes."""
import collections,copy,hashlib,json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=0x15d974;N=832;BASE=0x80010000
MODES=('chcr_pre_pause','otc_native_pause','gpu_native_pause','events','range_data','range_exec')
def require(v,m):
 if not v:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(root):
 b={'summary':json.loads((root/'summary.json').read_text()),'before':json.loads((root/'protected-before.json').read_text()),'after':json.loads((root/'protected-after.json').read_text()),'cases':{}}
 for mode in MODES:
  d=root/mode;c={'e':json.loads((d/'result.json').read_text()),'input':json.loads((d/'input.json').read_text()),'process':json.loads((d/'process.json').read_text()),'command':json.loads((d/'command.json').read_text()),'mips':(d/'self-authored-mips.bin').read_bytes()}
  for suffix in ('ram','fullram','vram'):
   for phase in ('before','callback','after'):
    p=d/f'{phase}.{suffix}'
    if p.exists():c[f'{phase}.{suffix}']=p.read_bytes()
  if (d/'accesses.jsonl').exists():c['accesses']=[json.loads(line)for line in(d/'accesses.jsonl').read_text().splitlines()]
  b['cases'][mode]=c
 return b
def validate(b,check_sources=True):
 summary=b['summary'];require(summary['protected_unchanged']and b['before']==b['after'],'protected source changed')
 require(len(b['before'])>=2,'protected source evidence absent')
 if check_sources:
  for name,h in summary['source_sha256'].items():require(sha((HERE/name).read_bytes())==h,'fixture source drift: '+name)
 for mode,c in b['cases'].items():
  e=c['e'];proc=c['process'];cmd=c['command']['argv']
  require(proc['returncode']==0 and not proc['timeout'],'process failure '+mode)
  require(proc['mips_sha256']==sha(c['mips']),'MIPS mismatch '+mode)
  require('-iso'not in cmd and '-run'not in cmd and c['command']['launch_paused'],'fresh paused no-disc launch '+mode)
  require(e['initial_state']=={'pc':0xbfc00000,'cycles':0},'initial state '+mode)
  if mode=='events':continue
  require(e['settings']=={'debug':True,'dynarec':False,'fastboot':False,'pcdrv':False,'ram8mb':False},'emulator settings '+mode)
  require(e['handles_enabled'] is True,'disabled handle '+mode)
  if mode.endswith('pause'):
   require(e['callback_count']==1 and e['marker_unchanged']and e['after']['marker']==0,'callback/post-CPU marker '+mode)
   require(e['pc_stable'] and e['after']['pc']==e['callback']['state']['pc'],'pause PC drift '+mode)
   require(e['after']['cycles']==e['callback']['state']['cycles'],'CPU executed after pause '+mode)
   require(len(c['before.fullram'])==0x200000 and len(c['callback.fullram'])==0x200000 and len(c['after.fullram'])==0x200000,'RAM dump length '+mode)
 c=b['cases']['chcr_pre_pause'];e=c['e'];h=e['callback']
 require((h['address'],h['width'],h['cause'])==(0x1f8010e8,4,'Lua Breakpoint'),'CHCR CPU hook identity')
 require(e['after']['pc']==c['input']['start_pc']and e['after']['chcr']==0,'CHCR SW already executed')
 require(c['before.ram']==c['callback.ram']==c['after.ram']==b'\xa5'*N,'CHCR owner mutation')
 require(c['before.fullram']==c['callback.fullram']==c['after.fullram'],'CHCR full RAM mutation')
 c=b['cases']['otc_native_pause'];e=c['e'];h=e['callback']
 expected=struct.pack('<208I',0xffffff,*range(P,P+N-4,4))
 require((h['address'],h['width'],h['cause'])==(P-4,N,'DMA channel 6 write'),'OTC shifted native report')
 require(e['after']['pc']==c['input']['start_pc']+4,'OTC start SW did not retire')
 require(c['callback.ram']==c['after.ram']==expected and c['before.ram']==b'\xa5'*N,'OTC entire chain not already written at callback')
 for phase in ('callback','after'):
  require(c[phase+'.fullram'][:P]==c['before.fullram'][:P]and c[phase+'.fullram'][P+N:]==c['before.fullram'][P+N:],'OTC out-of-target RAM mutation')
 require(h['state']['bcr']==208 and e['after']['bcr']==0,'OTC post-pause bookkeeping absent')
 c=b['cases']['gpu_native_pause'];e=c['e'];h=e['callback']
 require((h['address'],h['width'],h['cause'])==(P,12,'DMA channel 2 read'),'GPU pre-transfer callback identity')
 require(c['before.vram']==c['callback.vram']==bytes(1048576),'GPU callback must precede fill')
 require(c['after.vram']==struct.pack('<16H',*([31]*16))+bytes(1048576-32),'GPU remainder did not complete after callback pause')
 require(c['before.fullram']==c['callback.fullram']==c['after.fullram'],'GPU source/main RAM changed')
 require(h['state']['bcr']==0x10003 and e['after']['bcr']==3 and e['after']['madr']==P+12,'GPU bookkeeping after pause')
 c=b['cases']['events'];e=c['e'];events=[e['events'][str(i)] for i in range(1,len(e['events'])+1)]
 require(e['initial_pause_events']==0,'startup was running')
 require([r['name'] for r in events]==['ExecutionFlow::Reset','ExecutionFlow::Reset','ExecutionFlow::Run','ExecutionFlow::Pause'],'actual event firing')
 require(all(r['pc']==0xbfc00000 and r['cycles']==0 for r in events)and e['final_pc']==0xbfc00000 and e['final_cycles']==0,'event test ran guest')
 aliases=[s+m*0x200000 for s in(0,0x80000000,0xa0000000)for m in range(4)]
 c=b['cases']['range_data'];e=c['e'];events=c['accesses'];coverage=collections.Counter();pcs=set()
 expected=collections.Counter()
 for alias in aliases:
  for kind,op,width in(('Read',36,1),('Read',37,2),('Read',35,4),('Write',40,1),('Write',41,2),('Write',43,4)):
   for off in range(0,N,width):expected[(kind,op,alias+P+off,width)]+=1
  for kind,op in(('Read',34),('Read',38),('Write',42),('Write',46)):
   expected[(kind,op,alias+P,4)]+=4
 for r in events:
  require(r['pc']not in pcs,'duplicate data callback');pcs.add(r['pc'])
  offset=r['pc']-BASE;require(0<=offset<=len(c['mips'])-4 and offset%4==0,'data callback PC outside self-authored code')
  op=struct.unpack_from('<I',c['mips'],offset)[0]>>26
  require(r['cause']=='Lua Breakpoint','unexpected data cause')
  coverage[(r['kind'],op,r['address'],r['width'])]+=1
 require(coverage==expected and len(events)==35136,'data range/width/alias coverage')
 require(e['pass']and e['actual_count']==e['expected_count']==35136 and e['negative_access_count']==144 and not e['missing']and not e['mismatches'],'range data check result')
 c=b['cases']['range_exec'];e=c['e'];events=c['accesses'];coverage=collections.Counter()
 for r in events:
  require(r['kind']=='Exec'and r['width']==4 and r['pc']==r['address']and r['cause']=='Lua Breakpoint','Exec callback identity')
  coverage[r['address']]+=1
 require(coverage==collections.Counter(a+P+off for a in aliases for off in range(0,N,4))and len(events)==2496,'Exec range/alias coverage')
 require(e['pass']and e['actual_count']==e['expected_count']==2496 and not e['missing']and not e['mismatches'],'range Exec check result')
 return {'passed':True,'cases':6,'cpu_data_callbacks':35136,'cpu_exec_callbacks':2496,'cpu_nonoverlap_accesses_without_hit':144,'protected_sha256_entries':len(b['before']),'game_runs':0}

def negatives(b):
 tests=[]
 def test(name,change):
  q=copy.deepcopy(b);change(q)
  try:validate(q)
  except ValueError:tests.append(name);return
  raise ValueError('negative fixture accepted: '+name)
 test('protect_hash_changed',lambda q:q['after'].__setitem__(next(iter(q['after'])),'0'*64))
 test('CHCR_wrong_PC',lambda q:q['cases']['chcr_pre_pause']['e']['after'].__setitem__('pc',BASE))
 test('CHCR_committed',lambda q:q['cases']['chcr_pre_pause']['e']['after'].__setitem__('chcr',0x11000002))
 test('CHCR_full_RAM_changed',lambda q:q['cases']['chcr_pre_pause'].__setitem__('after.fullram',b'\x01'+q['cases']['chcr_pre_pause']['after.fullram'][1:]))
 test('post_pause_CPU_advanced',lambda q:q['cases']['gpu_native_pause']['e']['after'].__setitem__('cycles',99))
 test('post_pause_store_committed',lambda q:q['cases']['otc_native_pause']['e']['after'].__setitem__('marker',123))
 test('OTC_wrong_native_range',lambda q:q['cases']['otc_native_pause']['e']['callback'].__setitem__('address',P))
 test('OTC_incomplete_chain',lambda q:q['cases']['otc_native_pause'].__setitem__('callback.ram',b'\x00'*N))
 test('GPU_no_remaining_bulk',lambda q:q['cases']['gpu_native_pause'].__setitem__('after.vram',bytes(1048576)))
 test('GPU_already_done_at_callback',lambda q:q['cases']['gpu_native_pause'].__setitem__('callback.vram',q['cases']['gpu_native_pause']['after.vram']))
 test('disabled_range_handle',lambda q:q['cases']['range_data']['e'].__setitem__('handles_enabled',False))
 test('wrong_emulator_mode',lambda q:q['cases']['range_data']['e']['settings'].__setitem__('dynarec',True))
 test('missing_data_access',lambda q:q['cases']['range_data']['accesses'].pop())
 test('duplicate_data_access',lambda q:q['cases']['range_data']['accesses'].append(q['cases']['range_data']['accesses'][0]))
 test('wrong_raw_alias',lambda q:q['cases']['range_data']['accesses'][0].__setitem__('address',P+0x200000))
 test('missing_Exec_access',lambda q:q['cases']['range_exec']['accesses'].pop())
 test('startup_was_running',lambda q:q['cases']['events']['e'].__setitem__('initial_pause_events',1))
 test('wrong_event',lambda q:q['cases']['events']['e']['events']['3'].__setitem__('name','ExecutionFlow::Resume'))
 return {'negative_cases':len(tests),'all_rejected':True,'tests':tests}
if __name__=='__main__':
 root=Path(sys.argv[1]).resolve();bundle=load(root);result=validate(bundle)
 if '--negative-tests'in sys.argv:result['negative_tests']=negatives(bundle)
 print(json.dumps(result,indent=2))
