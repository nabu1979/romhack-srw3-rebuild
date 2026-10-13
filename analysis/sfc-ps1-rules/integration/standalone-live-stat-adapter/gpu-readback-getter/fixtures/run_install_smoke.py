#!/usr/bin/env python3
"""Re-test the unchanged phase76 observer installation with a reviewed binary."""
import argparse,shutil,sys
sys.dont_write_bytecode=True
import common as C
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--review-receipt');a=p.parse_args()
root=(C.HERE/a.output).resolve();C.need(root.is_relative_to(C.HERE)and not root.exists(),'fresh output only');build=C.spec(a.review_receipt);root.mkdir()
for name in('owner_observer.lua','owner_manifest.lua'):shutil.copyfile(C.PRIVATE/'phase76-owner-observer'/name,root/name)
sources={name:C.sha(root/name)for name in('owner_observer.lua','owner_manifest.lua')};sources['install_smoke.lua']=C.sha(C.HERE/'install_smoke.lua')
(root/'self-authored-mips.bin').write_bytes(b'');before=C.protect();C.dump(root/'protected-before.json',before);r=C.launch(root,'install_smoke.lua',build)
after={p:C.sha(p)for p in before};C.dump(root/'protected-after.json',after);C.need(C.sha(build['binary'])==build['binary_sha256'],'binary drift')
C.need(r['returncode']==0 and not r['timeout']and before==after and'evidence'in r,'install process')
e=r['evidence'];C.need(e['pass']and e['initial']==e['after_install'],'install state')
C.need((root/'before.fullram').read_bytes()==(root/'after_install.fullram').read_bytes(),'install RAM')
C.need(e['initial']['pc']==0xbfc00000 and e['initial']['cycles']==0 and e['next_tick']['pc']==0xbfc00000 and e['next_tick']['cycles']==0,'guest executed')
C.need(e['immediate_after_reset']['cycles']==0 and e['reset_summary']['rejection']=='reset_forbidden'and e['reset_is_stopped'],'reset stop')
v={'passed':True,'build':build,'source_sha256':sources,'hooks':e['hooks'],'listeners':e['listeners'],'all_handles_enabled':e['all_hooks_enabled']and e['hooks_enabled_after_gc'],'protected_unchanged':True,'protected_entries':len(before),'game_runs':0,'guest_instructions_executed':0,'unchanged_phase76_observer':True}
C.dump(root/'verified.json',v);print((root/'verified.json').read_text())
