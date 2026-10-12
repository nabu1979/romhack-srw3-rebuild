#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare a single bounded private run. Does not launch anything."""
import argparse,json,shutil
from capture_contract import *

def prepare(label):
 need(label and all(c.isalnum()or c in '-_'for c in label),'Label')
 plan=inspect();work=fresh(PRIVATE/label)
 app=ROOT/'private/tools/redux/squashfs-root/AppRun'
 paths={'app':app,'bios':app.parent/'usr/share/pcsx-redux/resources/openbios.bin','cue':BASE/'srw3.cue','disc':BASE/'srw3.bin','native_exe':BASE/'boot.exe','build':BASE/'build.json',
 'original_disc':ROOT/'private/inputs/disc/srw3.bin','original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe',
 'card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd','card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd',
 'observer':HERE/'observe_load.lua','contract':HERE/'capture_contract.py','preparer':Path(__file__).resolve(),'runner':HERE/'run_capture.py'}
 pinned=json.loads((ROOT/'episode-title/fade-control/private/short-fades-01/run.json').read_text())['input_sha256']
 hashes={k:digest(p)for k,p in paths.items()}
 for k in ['app','bios','cue','disc','original_disc','original_exe','card1','card2']:need(hashes[k]==pinned[k],'Previously verified input '+k)
 need(hashes['native_exe']==pinned['exe'],'Previously verified native EXE')
 source=paths['observer'].read_text()
 for s in ['writeU8','writeU16','writeU32','loadSaveState','saveSaveState','loadExe','regs.pc=','ffi.cast(\'uint8_t']:
  need(s not in source,'Read-only observer guard '+s)
 work.mkdir()
 for i in [1,2]:shutil.copyfile(paths['card'+str(i)],work/('card'+str(i)+'.mcd'))
 (work/'expected-exe.payload').write_bytes(paths['native_exe'].read_bytes()[2048:])
 config={'frames':18000,'functions':FUNCTIONS,'gates':plan['gates'],**{k:plan['scope'][k]for k in ['begin_fetch','black_tail_end_fetch','stop_fetch']}}
 (work/'config.lua').write_text('return '+lua(config)+'\n')
 manifest={'schema':'srw3-load-run-preparation-v1','paths':{k:str(p)for k,p in paths.items()},'input_sha256':hashes,'config_sha256':digest(work/'config.lua'),'expected_sha256':digest(work/'expected-exe.payload'),'plan':plan,'emulator_launch_count':0,'ram_writes':0,'snapshot_restore':False}
 (work/'prepared.json').write_text(json.dumps(manifest,indent=2)+'\n')
 for k,p in paths.items():need(digest(p)==hashes[k],'Input changed during preparation '+k)
 return work,manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('label');a=p.parse_args();w,m=prepare(a.label);print(json.dumps({'prepared':str(w),'gates':len(m['plan']['gates']),'emulator_launch_count':0}))
