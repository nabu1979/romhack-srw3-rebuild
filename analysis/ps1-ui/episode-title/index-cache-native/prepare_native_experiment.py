# SPDX-License-Identifier: MIT
"""Freeze a native media A/B experiment. Never builds media or starts an emulator.

Input build manifest interface is documented by --describe-interface. Paths must
be local absolute files. A manifest is evidence, not authorization to launch.
"""
import argparse, ctypes, hashlib, json, os, re, shutil, struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIVATE=HERE.parent/'private'
ARENA=0x8015D974; ARENA_BYTES=2048; HELPER=ARENA+64; TAIL=ARENA+1984
TABLE=0x8011D0FC; DATA=ARENA+36; BIAS=DATA-179*8
BASE_OBSERVER_SHA='39a1c3b7e8351410fe87fbde898e4ce14311c2726449596c65d0590238cac611'
FROZEN_HOST_SHA='9113d15776c400e4f9f27b4f7380630cb3f7ed7b020cb4cd6605f8520f067f0c'
INTERFACE={
 'schema':'srw3-native-index-build-v1',
 'control':{'exe':'/absolute/cache-free/boot.exe','cue':'/absolute/cache-free/srw3.cue','disc':'/absolute/cache-free/srw3.bin','sha256':{'exe':'SHA256','cue':'SHA256','disc':'SHA256'}},
 'candidate':{'exe':'/absolute/native/boot.exe','cue':'/absolute/native/srw3.cue','disc':'/absolute/native/srw3.bin','sha256':{'exe':'SHA256','cue':'SHA256','disc':'SHA256'}},
 'helper':{'address':HELPER,'bytes':'integer, 4..1920, multiple of 4','sha256':'SHA256','carrier_offset':128,'copy_bytes':1920},
 'bootstrap':{'bytes':'integer, 4..128, multiple of 4'},
 'observer':{
  'labels':{'bootstrap_entry':0x8013C000,'copy_begin':'PC','copy_end':'PC after final copy store','flush_call':'PC of JAL FlushCache','flush_return':'PC after FlushCache returns','original_entry':0x80054274,'init_entry':'PC','init_return':0x80054310},
  'functions':[{'name':'init/async/sync/fill/scope, plus optional guard','entry':'helper PC','returns':['destination PC after return delay slot'],'max_stack_bytes':'integer','allowed_registers':['native outputs only']}],
  'access_policy':[{'pc':'exact guest PC','kind':'Read or Write','address':'first allowed address','bytes':'range size','width':'1, 2 or 4'}],
  'metadata':{'magic':0x43495831,'canary':0x5AC3A53C,'active_state':1,'ended_state':2,'initialized_state':0},
 },
 'gates':{'static_model_pass':True,'media_integrity_pass':True},
}

def need(x,message):
 if not x: raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def syntax(path):
 lib=ctypes.CDLL('liblua5.4.so.0');lib.luaL_newstate.restype=ctypes.c_void_p
 lib.luaL_loadfilex.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p]
 lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p];lib.lua_tolstring.restype=ctypes.c_char_p
 lib.lua_close.argtypes=[ctypes.c_void_p];state=lib.luaL_newstate()
 try:need(lib.luaL_loadfilex(state,os.fsencode(path),None)==0,'Lua syntax: '+str(lib.lua_tolstring(state,-1,None)))
 finally:lib.lua_close(state)
def check_compiler_gate(evidence,app,source_bytes,revision=7):
 need(evidence.get('schema')=='srw3-native-observer-luajit-gate-v1'and evidence.get('revision')==revision,'Native observer compiler evidence identity')
 need(evidence.get('passed')is True and evidence.get('returncode')==0 and evidence.get('inputs_unchanged')is True,'Same-runtime LuaJIT gate passed')
 need(evidence.get('guest_cycles_before')==evidence.get('guest_cycles_after')==0 and evidence.get('game_trial_launches')==0,'Compiler-only zero guest cycles')
 need(evidence.get('compiler_process_count')==1 and evidence.get('total_revision_compiler_processes')==(1 if revision==7 else 2),'Separate compiler validation process accounting')
 need(evidence.get('host_callback_cases')==(42 if revision==5 else(71 if revision==6 else 82)) and evidence.get('closure_upvalue_limit')==55 and evidence.get('archived04_rejection_required')is True,'Same-runtime host callback and negative compiler gates')
 need(evidence.get('app_sha256')==digest(app),'Compiler runtime equals trial runtime')
 need(evidence.get('source_sha256')=={name:sha(content)for name,content in source_bytes.items()},'Compiler-tested source identities equal planned runtime')
 need(all(digest(path)==h for path,h in evidence['protected_input_sha256'].items()),'Compiler inputs remain unchanged')
 return {'same_runtime_compile_and_callbacks':True,'guest_cycles':0,'host_callback_cases':evidence['host_callback_cases'],'compiler_processes':evidence['total_revision_compiler_processes'],'game_trial_launches':0}
def lua(value):
 if value is None:return 'nil'
 if isinstance(value,bool):return str(value).lower()
 if isinstance(value,int):return str(value)
 if isinstance(value,str):return json.dumps(value,ensure_ascii=True)
 if isinstance(value,list):return '{'+','.join(lua(x)for x in value)+'}'
 if isinstance(value,dict):return '{'+','.join('['+lua(k)+']='+lua(v)for k,v in sorted(value.items()))+'}'
 raise ValueError('Unsupported Lua manifest value')
def word(exe,address):return struct.unpack_from('<I',exe,2048+address-0x80010000)[0]

def bios_epc_policy(bios,revision=7):
 raw=Path(bios).read_bytes();need(sha(raw)=='23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f','Pinned OpenBIOS observer source')
 result={'bios_sha256':sha(raw),'vectors_source_blob':'70367583247abc3782759ab13266350af5b48f23'}
 for name,address,offset,length,expected in [('handler',0x26ac,0x20118,128,'107930187ee7ddd1bb31a42aca5df2a523338b92a8a7d794ff8d5ae5cff0b68a'),('return',0x28dc,0x20348,180,'68f0225533e8ffae4f7bd36e0f660b672f3728fbc3d023a0b10fdd062a811fc0')]:
  section=raw[offset:offset+length];need(len(section)==length and sha(section)==expected,'Pinned BIOS '+name+' sequence hash')
  result[name+'_address']=address;result[name+'_words']=list(struct.unpack('<'+'I'*(length//4),section))
 if revision>=7:
  section=raw[0x21020:0x21020+52];need(len(section)==52 and sha(section)=='f0cbd68bfe88f9588ab2d83de94160a4331a94a949bd56641aa0b3c90983516f','Pinned BIOS card fast-return tail hash')
  result['card_fast_address']=0x35b4;result['card_fast_words']=list(struct.unpack('<13I',section))
 return result

def check_build(manifest):
 need(manifest.get('schema')=='srw3-native-index-build-v1','Native build schema')
 for mode in ['control','candidate']:
  obj=manifest[mode]
  for name in ['exe','cue','disc']:
   path=Path(obj[name]);need(path.is_absolute()and path.is_file(),'Absolute existing '+mode+' '+name)
   need(digest(path)==obj['sha256'][name],'Build input hash '+mode+' '+name)
 need(manifest['gates'].get('static_model_pass')is True and manifest['gates'].get('media_integrity_pass')is True,'Static/model and media gates must pass before freezing')
 need(digest(HERE/'native_cache.py')==manifest['native_source_sha256'],'Native source still matches built/modelled helper')
 need(digest(HERE/'model-evidence.json')==manifest['model_evidence_sha256'],'Native independent model evidence identity')
 a=Path(manifest['control']['exe']).read_bytes();b=Path(manifest['candidate']['exe']).read_bytes()
 need(a[:8]==b[:8]==b'PS-X EXE','PS-X EXE magic')
 need(len(a)==1230848 and len(b)==1232896,'Original601/candidate602 sector file sizes')
 need(struct.unpack_from('<II',a,0x18)==(0x80010000,0x12c000),'Control original load contract')
 need(struct.unpack_from('<II',b,0x18)==(0x80010000,0x12c800),'Candidate extended load contract')
 need(struct.unpack_from('<I',a,0x10)[0]==0x80054274 and struct.unpack_from('<I',b,0x10)[0]==0x8013c000,'Original/native entry')
 need(struct.unpack_from('<I',b,0x30)[0]==struct.unpack_from('<I',a,0x30)[0]==0x801ffff0,'Unchanged EXE header SP; runtime loader SP separately observed')
 for address,original in [(0x800542c8,0x2484d970),(0x80058dfc,0x8c700000),(0x80059044,0x8c680000),(0x80069d30,0x90430000),(0x800589bc,0x1053ffb5)]:
  need(word(a,address)==original,'Control original instruction '+hex(address))
 need(word(b,0x800542c8)==0x2484e170,'Native2048 heap startup instruction')
 need(word(a,TABLE)==word(b,TABLE)==0xffffffff,'Media global table remains original')
 helper=manifest['helper'];count=helper['bytes']
 need(helper['address']==HELPER and helper['copy_bytes']==1920 and helper['carrier_offset']==128 and isinstance(count,int)and 0<count<=1920 and count%4==0,'Helper owner')
 need(0<manifest['bootstrap']['bytes']<=128 and manifest['bootstrap']['bytes']%4==0,'Bootstrap owner')
 h=b[-2048+128:-2048+128+count] if 128+count<2048 else b[-1920:]
 need(len(h)==count and sha(h)==helper['sha256'],'Carrier helper bytes')
 need(sha(b[-1920:])==helper['copied_sha256']and b[-1920:]==h.ljust(1920,b'\0'),'Copied helper and zero padding identity')
 model=json.loads((HERE/'model-evidence.json').read_text());need(model['helper_sha256']==helper['sha256'],'Modelled helper equals media helper')
 obs=manifest['observer'];labels=obs['labels']
 for name in INTERFACE['observer']['labels']:need(isinstance(labels.get(name),int),'Missing integer observer label '+name)
 need(labels['bootstrap_entry']==0x8013c000 and labels['original_entry']==0x80054274 and labels['init_return']==0x80054310,'Fixed observer labels')
 need(all(0x8013c000<=labels[n]<0x8013c080 and labels[n]%4==0 for n in ['copy_begin','copy_end','flush_call','flush_return']),'Bootstrap marker owner')
 need(labels['copy_begin']<=labels['copy_end']<=labels['flush_call']<labels['flush_return'],'Bootstrap marker order')
 meta=obs['metadata'];need(meta=={'magic':0x43495831,'canary':0x5ac3a53c,'active_state':1,'ended_state':2,'initialized_state':0},'Metadata contract')
 names=set()
 for fn in obs['functions']:
  need(fn['name']not in names,'Unique helper counter');names.add(fn['name'])
  need(HELPER<=fn['entry']<HELPER+count and fn['entry']%4==0,'Function entry owner')
  need(fn['returns']and all(isinstance(x,int)and x%4==0 for x in fn['returns']),'Function return PCs')
  need(0<=fn['max_stack_bytes']<=128 and fn['max_stack_bytes']%4==0,'Bounded helper stack contract')
  need(set(fn.get('allowed_registers',[]))<=set(['v0','v1','s0','t0','ra']),'Only known native function outputs')
 need({'init','async','sync','fill','scope'}<=names,'Required helper function metrics')
 need(obs['access_policy'],'Exact native owner access policy required')
 for rule in obs['access_policy']:
  need(rule['kind']in ['Read','Write']and rule['width']in [1,2,4],'Access policy kind/width')
  pc=rule['pc'];lo=rule['address'];hi=lo+rule['bytes']
  need(rule['bytes']>0 and ARENA<=lo<hi<=ARENA+ARENA_BYTES,'Access policy wholly inside exact reserved owner')
  need((HELPER<=pc<HELPER+count or 0x8013c000<=pc<0x8013c080)and pc%4==0,'Access policy PC owner')
  instruction=word(b,pc)if pc<HELPER else struct.unpack_from('<I',h,pc-HELPER)[0]
  opcode=instruction>>26
  need(opcode in ({32,33,35,36,37}if rule['kind']=='Read'else{40,41,43}),'Policy PC actual load/store')
  need(rule['width']=={32:1,36:1,33:2,37:2,35:4,40:1,41:2,43:4}[opcode],'Policy width matches opcode')
  if rule['kind']=='Write'and lo<TAIL and hi>HELPER:
   need(0x8013c000<=pc<0x8013c080 and HELPER<=lo<hi<=TAIL,'Only bootstrap copy writes helper')
 return {'helper_sha256':sha(h),'helper_bytes':count,'bootstrap_bytes':manifest['bootstrap']['bytes'],'copy_bytes':1920,'instruction_policy_entries':len(obs['access_policy'])}

def transform(source):
 need(sha(source.encode())==BASE_OBSERVER_SHA,'Pinned accepted display observer')
 swaps=[
  ('local fadeRestore=nil;', 'local cache=nil\nlocal fadeRestore=nil;'),
  ("if finished then return end;finished=true;if fadeRestore", "if finished then return end;finished=true;if cache then local ok,err=pcall(cache.cleanup);if not ok then code=3;reason=reason..'; native observer cleanup '..tostring(err)end end;if fadeRestore"),
  ('local titleJobEnded=false', "cache=dofile(assert(os.getenv('PS1_NATIVE_CACHE_SOURCE')))({mem=mem,regs=regs,g=g,u8=u8,u16=u16,u32=u32,bytes=bytes,valid=valid,emit=emit,save=save,safe=safe,cfg=cfg,expectedExe=expectedExe})\nlocal titleJobEnded=false"),
  (" local p=g('v0');if not valid(p,1)then return end\n if selected[p]", " local p=g('v0');if not valid(p,1)then return end\n cache.vm(p)\n if selected[p]"),
  ("'Third delay consumers')\nend);return true end)", "'Third delay consumers');cache.boot()\nend);return true end)"),
  (' frame=frame+1\n', ' frame=frame+1\n cache.tick()\n'),
 ]
 for old,new in swaps:
  need(source.count(old)==1,'Unique observer anchor '+old[:55]);source=source.replace(old,new)
 need(not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',source),'No PC/GPR assignments')
 return source

def prepare(build_manifest,revision=7):
 need(isinstance(revision,int)and revision in (1,2,3,4,5,6,7),'Only explicit native revisions1/2/3/4/5/6/7; prior freezes/runs cannot be overwritten')
 build_manifest=Path(build_manifest).resolve();build=json.loads(build_manifest.read_text());gates=check_build(build)
 frozen=PRIVATE/('frozen-%02d'%revision);need(not os.path.lexists(frozen),'Fresh frozen directory only')
 baseline=ROOT/'episode-title/fade-control/private/short-fades-01'
 prototype=ROOT/'episode-title/index-cache-prototype/private/frozen-03'
 old=json.loads((prototype/'freeze.json').read_text());report=json.loads((baseline/'run.json').read_text())
 need(digest(prototype/'observe_native.lua')==FROZEN_HOST_SHA,'Completed host prototype frozen observer')
 paths={k:Path(v)for k,v in old['paths'].items()if k in ['app','bios','original_disc','original_exe','card1','card2','opening_observer','base_observer','entry_observer']}
 paths.update(build_manifest=build_manifest,addon=HERE/'observe_native_cache.lua',preparer=HERE/'prepare_native_experiment.py',runner=HERE/'run_native_experiment.py',analyzer=HERE/'analyze_native_experiment.py',reference_events=baseline/'events.jsonl',reference_config=baseline/'config.lua',prototype_freeze=prototype/'freeze.json',native_source=HERE/'native_cache.py',native_model_evidence=HERE/'model-evidence.json')
 for mode in ['control','candidate']:
  for k in ['exe','cue','disc']:paths[mode+'_'+k]=Path(build[mode][k])
 hashes={k:digest(v)for k,v in paths.items()}
 for k in ['app','bios','original_disc','original_exe','card1','card2','opening_observer','entry_observer']:
  need(hashes[k]==report['input_sha256'][k]==old['input_sha256'][k],'Accepted input '+k)
 for k in ['exe','cue','disc']:need(hashes['control_'+k]==old['input_sha256'][k],'Control original title medium '+k)
 need(hashes['base_observer']==BASE_OBSERVER_SHA,'Base observer source')
 source=transform(paths['base_observer'].read_text());addon=paths['addon'].read_text()
 need(not re.search(r'(?:write(?:U(?:8|16|32)|At)|loadSaveState|loadExe|regs\.(?:pc|GPR)\s*=)',addon),'Read-only native cache observer')
 conf=dict(build['observer']);conf.update(helper=build['helper'],bootstrap=build['bootstrap'])
 with paths['control_disc'].open('rb')as f:f.seek(230643*2352+24);system=f.read(61)
 need(sha(system)==build['system_cnf_sha256'],'Unchanged SYSTEM.CNF source bytes');conf['system_cnf_hex']=system.hex()
 if revision>=6:conf['bios_epc_policy']=bios_epc_policy(paths['bios'],revision)
 manifest_lua='return '+lua(conf)+'\n';compiler_validation=None
 if revision>=5:
  evidence_path=PRIVATE/('observer-notes/luajit-gate-revision%02d.json'%revision)
  compiler_validation=check_compiler_gate(json.loads(evidence_path.read_text()),paths['app'],{'observe_native_cache.lua':addon.encode(),'observe_native.lua':source.encode(),'observe_entry.lua':paths['entry_observer'].read_bytes(),'native-manifest.lua':manifest_lua.encode()},revision)
  compiler_validation['evidence_sha256']=digest(evidence_path)
 for mode in ['control','candidate']:need(not os.path.lexists(PRIVATE/('%s-%02d'%(mode,revision))),'Fresh paired run')
 frozen.mkdir();(frozen/'observe_native.lua').write_text(source)
 shutil.copyfile(paths['addon'],frozen/'observe_native_cache.lua');shutil.copyfile(paths['entry_observer'],frozen/'observe_entry.lua')
 frozen_build=dict(build);(frozen/'native-build.json').write_text(json.dumps(frozen_build,indent=2)+'\n')
 (frozen/'native-manifest.lua').write_text(manifest_lua)
 for p in frozen.glob('*.lua'):syntax(p)
 expected=sorted(prototype.glob('expected-*.bin'))
 for p in expected:need(digest(p)==digest(baseline/p.name),'Frozen accepted display asset '+p.name)
 for mode in ['control','candidate']:
  run=PRIVATE/('%s-%02d'%(mode,revision));run.mkdir();(run/'opening').mkdir()
  for p in expected:shutil.copyfile(p,run/p.name)
  (run/'expected-exe.payload').write_bytes(paths[mode+'_exe'].read_bytes()[2048:])
  for i in [1,2]:shutil.copyfile(paths['card'+str(i)],run/('card'+str(i)+'.mcd'))
  shutil.copyfile(prototype/'opening/config.lua',run/'opening/config.lua')
  cfg=(baseline/'config.lua').read_text();need(cfg.startswith('return {'),'Baseline configuration')
  (run/'config.lua').write_text(cfg.replace('return {','return {native_cache_candidate='+str(mode=='candidate').lower()+',',1))
 manifest={'schema':'srw3-native-index-paired-freeze-v1','revision':revision,'paths':{k:str(v)for k,v in paths.items()},'input_sha256':hashes,'build_contract':gates,'frozen_source_sha256':{p.name:digest(p)for p in frozen.iterdir()if p.is_file()},'runs':{},'launches_before_freeze':0,'control_original_heap_and_code':True,'host_cache_writes':0}
 if compiler_validation:manifest['compiler_validation']=compiler_validation
 for mode in ['control','candidate']:
  run=PRIVATE/('%s-%02d'%(mode,revision));manifest['runs'][mode]={str(p.relative_to(run)):digest(p)for p in run.rglob('*')if p.is_file()}
 if revision>=2:
  previous_path=PRIVATE/('frozen-%02d/freeze.json'%(revision-1));previous=json.loads(previous_path.read_text())
  need(previous['revision']==revision-1,'Recovery retains first immutable freeze')
  before_sources=previous['frozen_source_sha256'];after_sources=manifest['frozen_source_sha256']
  need(set(before_sources)==set(after_sources),'Recovery does not add/remove runtime sources')
  changed=sorted(name for name in before_sources if before_sources[name]!=after_sources[name])
  need(changed==(['native-manifest.lua','observe_native_cache.lua']if revision>=6 else['observe_native_cache.lua']),'Only authorized runtime observer sources may change in recovery')
  if revision==6:
   original_conf=dict(conf);original_conf.pop('bios_epc_policy');need(sha(('return '+lua(original_conf)+'\n').encode())==before_sources['native-manifest.lua'],'Only private BIOS observation metadata added to native manifest')
  if revision==7:
   original_conf=dict(conf);original_conf['bios_epc_policy']=dict(conf['bios_epc_policy']);original_conf['bios_epc_policy'].pop('card_fast_address');original_conf['bios_epc_policy'].pop('card_fast_words');need(sha(('return '+lua(original_conf)+'\n').encode())==before_sources['native-manifest.lua'],'Only private 52-byte fast-tail metadata added')
  need(previous['runs']==manifest['runs'],'Display/native manifests/assets/cards/input configuration unchanged')
  allowed_source_changes={'addon','preparer','runner','analyzer'}
  need(set(previous['input_sha256'])==set(hashes),'Recovery input inventory unchanged')
  need(all(hashes[k]==v for k,v in previous['input_sha256'].items()if k not in allowed_source_changes),'Native build/media/display/model/environment inputs unchanged')
  manifest['observer_recovery']={'previous_revision':revision-1,'previous_freeze_sha256':digest(previous_path),'changed_runtime_sources':changed,'all_run_setup_hashes_identical':True,'scope':'Known pinned 52-byte card fast-return tail observation only; native code/media unchanged'if revision==7 else'Exact pinned BIOS EPC instruction reader and HI/LO preservation observation only; native code/media unchanged'if revision==6 else'Observer CD counter storage consolidation for LuaJIT upvalue limit; media/native code and conditions unchanged'if revision==5 else'Bounded CD observer accounting correction only; media/native code unchanged'}
 (frozen/'freeze.json').write_text(json.dumps(manifest,indent=2)+'\n')
 need({k:digest(p)for k,p in paths.items()}==hashes,'Protected inputs unchanged during freeze')
 return manifest

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build-manifest',type=Path);p.add_argument('--freeze',action='store_true');p.add_argument('--describe-interface',action='store_true');p.add_argument('--revision',type=int,choices=[1,2,3,4,5,6,7],default=7);a=p.parse_args()
 if a.describe_interface:print(json.dumps(INTERFACE,indent=2))
 else:
  need(a.freeze and a.build_manifest,'Explicit --freeze --build-manifest required');m=prepare(a.build_manifest,a.revision);print(json.dumps({'paired_sources_frozen':True,'launches':0,'contract':m['build_contract']}))
