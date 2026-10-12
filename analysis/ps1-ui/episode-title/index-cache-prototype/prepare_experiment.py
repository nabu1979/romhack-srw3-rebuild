# SPDX-License-Identifier: MIT
"""Freeze paired experiment sources and inputs. Never starts an emulator."""
import argparse, ctypes, hashlib, json, os, re, shutil, sys
from pathlib import Path
from cache_contract import inspect, need, sha
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIVATE=HERE.parent/'private'
BASE_OBSERVER_SHA='39a1c3b7e8351410fe87fbde898e4ce14311c2726449596c65d0590238cac611'

def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()

def syntax(path):
 lib=ctypes.CDLL('liblua5.4.so.0');lib.luaL_newstate.restype=ctypes.c_void_p
 lib.luaL_loadfilex.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p]
 lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p];lib.lua_tolstring.restype=ctypes.c_char_p
 lib.lua_close.argtypes=[ctypes.c_void_p]
 L=lib.luaL_newstate()
 try:
  code=lib.luaL_loadfilex(L,os.fsencode(path),None)
  need(code==0,'Lua syntax: '+str(lib.lua_tolstring(L,-1,None)))
 finally:lib.lua_close(L)

def transform(source):
 need(sha(source.encode())==BASE_OBSERVER_SHA,'Pinned accepted display observer')
 swaps=[
  ('local fadeRestore=nil;', 'local cache=nil\nlocal fadeRestore=nil;'),
  ("if finished then return end;finished=true;if fadeRestore", "if finished then return end;finished=true;if cache then local ok,err=pcall(cache.cleanup);if not ok then code=3;reason=reason..'; cache cleanup '..tostring(err)end end;if fadeRestore"),
  ('local titleJobEnded=false', "cache=dofile(assert(os.getenv('PS1_CACHE_SOURCE')))({mem=mem,regs=regs,g=g,u8=u8,u16=u16,u32=u32,bytes=bytes,valid=valid,emit=emit,save=save,safe=safe,cfg=cfg,expectedExe=expectedExe})\nlocal titleJobEnded=false"),
  (" local p=g('v0');if not valid(p,1)then return end\n if selected[p]", " local p=g('v0');if not valid(p,1)then return end\n cache.vm(p)\n if selected[p]"),
  ("'Third delay consumers')\nend);return true end)", "'Third delay consumers');cache.boot()\nend);return true end)"),
  (' frame=frame+1\n', ' frame=frame+1\n cache.tick()\n'),
 ]
 for old,new in swaps:
  need(source.count(old)==1,'Unique observer anchor '+old[:55]);source=source.replace(old,new)
 need(not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',source),'No PC/GPR assignments')
 return source

def prepare(revision=3):
 need(revision==3,'Only reviewed revision3 preparation')
 frozen=PRIVATE/('frozen-%02d'%revision);need(not os.path.lexists(frozen),'Fresh experiment only')
 baseline=ROOT/'episode-title/fade-control/private/short-fades-01'
 report=json.loads((baseline/'run.json').read_text())
 oldpaths={
 'app':ROOT/'private/tools/redux/squashfs-root/AppRun',
 'bios':ROOT/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin',
 'cue':ROOT/'episode-title/native-map-overlay/private/build-01/srw3.cue',
 'disc':ROOT/'episode-title/native-map-overlay/private/build-01/srw3.bin',
 'exe':ROOT/'episode-title/native-map-overlay/private/build-01/boot.exe',
 'original_disc':ROOT/'private/inputs/disc/srw3.bin',
 'original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe',
 'card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd',
 'card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd',
 'opening_observer':ROOT/'ui-integrated/opening-frames/public/observe_opening.lua',
 'base_observer':ROOT/'episode-title/fade-control/public/observe_native.lua',
 'entry_observer':ROOT/'episode-title/fade-control/public/observe_entry.lua',
 'addon':HERE/'observe_cache.lua','preparer':Path(__file__),'runner':HERE/'run_experiment.py',
 'contract':HERE/'cache_contract.py'}
 hashes={k:digest(p)for k,p in oldpaths.items()}
 for k in ['app','bios','cue','disc','exe','original_disc','original_exe','card1','card2','opening_observer','entry_observer']:
  need(hashes[k]==report['input_sha256'][k],'Accepted run input '+k)
 need(hashes['base_observer']==BASE_OBSERVER_SHA,'Base observer source')
 original=oldpaths['original_exe'].read_bytes();payload=(baseline/'expected-exe.payload').read_bytes()
 source_check=inspect(original,payload)
 source=transform(oldpaths['base_observer'].read_text())
 frozen.mkdir();(frozen/'observe_native.lua').write_text(source)
 shutil.copyfile(oldpaths['addon'],frozen/'observe_cache.lua');shutil.copyfile(oldpaths['entry_observer'],frozen/'observe_entry.lua')
 for n in ['observe_native.lua','observe_cache.lua','observe_entry.lua']:syntax(frozen/n)
 need(all(x not in source for x in ['loadSaveState','loadExe','regs.pc=']),'No execution shortcuts')
 # Shared frozen input files are copied from a completed natural baseline and independently identity-gated.
 expected=list(baseline.glob('expected-*.bin'))+[baseline/'expected-exe.payload']
 for p in expected:shutil.copyfile(p,frozen/p.name)
 need((frozen/'expected-exe.payload').read_bytes()==oldpaths['exe'].read_bytes()[2048:],'Expected image source')
 opening=frozen/'opening';opening.mkdir();shutil.copyfile(baseline/'opening/config.lua',opening/'config.lua')
 for mode in ['control','candidate']:
  run=PRIVATE/(mode+'-%02d'%revision);need(not os.path.lexists(run),'Fresh paired run');run.mkdir()
  for p in expected:shutil.copyfile(frozen/p.name,run/p.name)
  for i in [1,2]:shutil.copyfile(oldpaths['card'+str(i)],run/('card'+str(i)+'.mcd'))
  (run/'opening').mkdir();shutil.copyfile(opening/'config.lua',run/'opening/config.lua')
  cfg=(baseline/'config.lua').read_text();need(cfg.startswith('return {'),'Baseline configuration')
  (run/'config.lua').write_text(cfg.replace('return {','return {cache_candidate='+str(mode=='candidate').lower()+',',1))
 manifest={'schema':'srw3-cache-paired-freeze-v1','paths':{k:str(v)for k,v in oldpaths.items()},'input_sha256':hashes,
  'frozen_source_sha256':{p.name:digest(p)for p in frozen.glob('*.lua')},
  'source_contract':source_check,'runs':{},'launches_before_freeze':0,'revision':revision}
 for mode in ['control','candidate']:
  run=PRIVATE/(mode+'-%02d'%revision);manifest['runs'][mode]={str(p.relative_to(run)):digest(p)for p in run.rglob('*')if p.is_file()}
 (frozen/'freeze.json').write_text(json.dumps(manifest,indent=2)+'\n')
 need({k:digest(p)for k,p in oldpaths.items()}==hashes,'Protected sources unchanged during prepare')
 return manifest

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--freeze',action='store_true');a=p.parse_args();need(a.freeze,'Explicit --freeze')
 m=prepare();print(json.dumps({'source_gates':m['source_contract']['instruction_gates'],'paired_sources_frozen':True,'launches':0}))
