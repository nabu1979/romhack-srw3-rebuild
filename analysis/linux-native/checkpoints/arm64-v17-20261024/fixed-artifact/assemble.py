#!/usr/bin/env python3
"""Assemble a fresh private v17 milestone only after final ARM runtime/source-save review.
No game execution, download, installation, Git/Drive write or existing-file replacement.
See RECIPE.md. The --arm-summary schema contract is described in CLI.md.
"""
from pathlib import Path
import argparse, hashlib, json, re, stat, zipfile

R = Path(__file__).resolve().parents[2]
D = 'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/'
X86 = 'build/runtime-v4-fresh/SRW3_UI_x86_v17_primary_lethal_candidate'
ARM = 'build/arm64-v17/SRW3_ARM64_v17_internal_candidate'
XHASH = '06c3219366d3b19e2534fae46274479be5789f424552c26dec9b98fd4b993630'
NAME = 'SRW3_skip_v17_fixed_20261024.zip'
REPO = 'nabu1979/romhack-srw3-rebuild'
COUNTS = ('confirmed','calculation','branch_accept','commit_complete','completed','sequence_reject','source_reject','cancelled','timeline_change')
RESOURCES = ('action_resource_byte','money','money_aggregate','experience_aggregate')
LIMITS = [
 'Scoped v17 skip milestone, not all-combat or whole-project completion.',
 'QEMU is not physical PortMaster performance, control, firmware or audio verification.',
 'Special/link/unknown recipient and unsupported continuation paths remain outside verified skip scope.',
 'Raw persistence differences remain reported; no whole-RAM/RNG or full-campaign equivalence claim.',
 'Diagnostic binaries retain debug-server capability. This is not a no-listener user release.',
 'Dependencies, BIOS and owner game inputs are not bundled; this ZIP cannot run standalone.',
]

def require(ok, why):
 if not ok: raise ValueError(why)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text())
def hval(x): require(isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x), 'invalid SHA256'); return x
def integer(x): require(type(x) is int and x>=0, 'expected nonnegative integer'); return x
def boolean(x): require(type(x) is bool, 'expected boolean'); return x
def local(p):
 p=p if p.is_absolute() else R/p
 require(p.is_file() and not p.is_symlink() and R in p.resolve().parents, 'invalid local input '+str(p))
 return p

def aggregate(x, expected_hash, arm=False):
 require(x.get('schema') in {'post-v17-continuation-save-cold-aggregate-v1','post-v17-arm-continuation-save-cold-aggregate-v1'}, 'runtime schema')
 require(x.get('binary_sha256')==expected_hash and x.get('source_unchanged') is True, 'runtime binary/source mismatch')
 runs={}
 for key,loads in [('continuous',1),('cold',0)]:
  q=x['runs'][key]
  require(type(q['runtime_exit']) is int and q['runtime_exit']==0, 'runtime did not exit normally')
  require(q['observed_pst_load_count']==loads and q['controls_allowlist_and_no_protocol_override'] is True, 'control evidence')
  counts=q['last_audit_counts']
  if key=='continuous':
   require(counts['commit_complete']>=2 and counts['completed']>=1 and counts['sequence_reject']==0, 'continuation incomplete')
   require(q['pool_restore_count']>=1 and q['metadata_restore_count']>=1, 'restoration missing')
  require(counts is None or set(COUNTS).issubset(counts), 'audit fields')
  runs[key]={'runtime_exit':0,'observed_pst_load_count':loads,
   'controls_allowlist_and_no_protocol_override':True,
   'last_audit_counts':None if counts is None else {k:integer(counts[k]) for k in COUNTS},
   'pool_restore_count':integer(q['pool_restore_count']), 'metadata_restore_count':integer(q['metadata_restore_count']),
   'quit_response_ok':[boolean(v) for v in q.get('quit_response_ok',[])]}
 s=x['save_cold']
 required=('same_binary','original_seed_card_preserved','seed_card_header_directory_checksums_valid','cold_card_final_equal_to_seed','all_three_endpoints_MAP','selected_actor_semantic_and_robot_pilot_fields_equal')
 require(all(s.get(k) is True for k in required), 'save/cold persistent checks incomplete')
 require(all(s['persistent_resources_equal'].get(k) is True for k in RESOURCES), 'persistent resource mismatch')
 require(s['unclassified_difference_count']==0, 'unclassified persistent difference')
 cleaned={k:True for k in required}
 cleaned.update({'persistent_resources_equal':{k:True for k in RESOURCES},
  'selected_actor_count':integer(s['selected_actor_count']), 'raw_actor_metrics_equal':boolean(s['raw_actor_metrics_equal']),
  'selected_actor_blink_only_difference_count':integer(s['selected_actor_blink_only_difference_count']),
  'withdrawn_zero_HP_ammo_zeroed_difference_count':integer(s['withdrawn_zero_HP_ammo_zeroed_difference_count']),
  'unclassified_difference_count':0})
 # ARM author must attest these after viewing actual composed UI; process exit alone is insufficient.
 ui=None
 if arm:
  ui=x['ui_verified']
  required_ui=('skip_map_result','save_complete_dialog','cold_title_continue','map_controls_after_continue')
  require(all(ui.get(k) is True for k in required_ui), 'ARM UI review incomplete')
  require(x.get('non_none_token_failure_count')==0 and x.get('binary_unchanged') is True, 'ARM ownership/binary failure')
  ui={k:True for k in required_ui}
 return {'binary_sha256':expected_hash,'source_unchanged':True,'runs':runs,'save_cold':cleaned,'ui_verified':ui}

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--source-commit',required=True)
 ap.add_argument('--source-save-receipt',type=Path,required=True)
 ap.add_argument('--arm-summary',type=Path,required=True)
 ap.add_argument('--output-dir',type=Path,required=True)
 ap.add_argument('--assemble-reviewed',action='store_true',required=True)
 a=ap.parse_args(); require(re.fullmatch('[0-9a-f]{40}',a.source_commit), 'full source commit required')
 out=a.output_dir if a.output_dir.is_absolute() else R/a.output_dir
 require(not out.exists() and not out.is_symlink(), 'fresh output required')
 require((R/'private') in out.resolve().parents and out.parent.is_dir(), 'output must be fresh directory within existing private parent')
 receipt=read(local(a.source_save_receipt))
 require(receipt.get('commit')==a.source_commit and receipt.get('main')==a.source_commit,'source commit/main receipt mismatch')
 require(receipt.get('readbacks') and all(q.get('match') is True for q in receipt['readbacks']), 'source save readback incomplete')
 xb=local(Path(X86)); ab=local(Path(ARM)); xbmeta=read(local(Path('private/primary-lethal-impact-v17-build/BUILD.json')))
 arm_build=read(local(Path('build/arm64-v17/BUILD.json'))); audit_path=local(Path('build/arm64-v17/ELF_AUDIT.json')); audit=read(audit_path)
 ah=sha(ab); require(sha(xb)==XHASH==xbmeta['sha256'], 'x86 binary mismatch')
 require(ah==arm_build['binary_sha256']==audit['binary_sha256'], 'ARM final binary mismatch')
 require(arm_build['build_exit_code']==0 and arm_build['protected_unchanged'] is True and arm_build['architecture']=='AArch64', 'ARM build incomplete')
 require(arm_build['elf_audit_sha256']==sha(audit_path) and audit['architecture']=='AArch64' and audit['class']=='ELF64', 'ELF audit mismatch')
 require(audit['private_rpath_present'] is False, 'unexpected nonportable rpath')
 xs=local(Path(D+'post-v17-regression/RUNTIME_SUMMARY.json')); ars=local(a.arm_summary)
 verification={'x86_64':aggregate(read(xs),XHASH),'aarch64':aggregate(read(ars),ah,True),'limits':LIMITS}
 dependencies=[]
 for row in audit['closure']:
  p=local(Path(row['path'])); require(sha(p)==hval(row['sha256']), 'dependency changed')
  require(p.resolve()==ab.resolve() or (R/'private/arm64-v4-tooling/target') in p.resolve().parents, 'dependency outside target')
  dependencies.append({'name':p.name,'sha256':row['sha256'],'needed':row['needed'],'required_versions':row['required_versions'],'rpaths':row['rpaths']})
 sourcehash={}
 for n,h in xbmeta['authored_source_hashes'].items():
  require(n.startswith(D+'primary-lethal-impact-v17/') and Path(n).name in {'native_bridge.cpp','ordinary_numeric_context.h','presentation.cpp','presentation.h'}, 'unexpected authored source path')
  require(sha(local(Path(n)))==hval(h), 'authored source changed'); sourcehash[n]=h
 for version,names in [('generic-continuation-v15',['native_binding.cpp','native_binding.h','native_source.cpp','native_source.h']),('ordinary-pair-v10',['no_animation.cpp','no_animation.h'])]:
  for n in names:
   path=D+version+'/'+n; h=sha(local(Path(path)))
   require(h==xbmeta['private_source_snapshot_hashes'][n], 'retained authored source mismatch');sourcehash[path]=h
 prep_path=local(Path('private/project-arm64-v17/PREPARATION.json'));prep=read(prep_path)
 require(sha(prep_path)==arm_build['preparation_sha256'], 'ARM preparation manifest changed')
 for path,h in sourcehash.items():
  name=Path(path).name; target=local(Path('private/project-arm64-v17/candidate')/name)
  require(prep['outputs'].get('candidate/'+name)==h and sha(target)==h, 'ARM authored source differs '+name)
 source={'repository':REPO,'source_commit':a.source_commit,'authored_source_hashes':sourcehash,
  'build_source_manifest_sha256':arm_build['preparation_sha256'],
  'restore_entry':'analysis/linux-native/checkpoints/arm64-v4-20261021/preparation/README.md',
  'game_derived_sources_and_headers_bundled':False}
 dep={'aarch64':{'interpreter':audit['interpreter'],'max_required_versions':audit['max_required_versions'],'closure':dependencies},
      'dependency_binaries_bundled':False,'x86_64_dependency_closure_reaudited_for_this_archive':False,
      'restore_note':'Use committed isolated tooling/dependency recipes and separately preserved private project inputs; archive is not standalone.'}
 readme='''SRW3 skip v17 — private fixed internal checkpoint\n\nCurrent scoped skip implementation, not all-combat/project completion.\nThe native binaries contain transformed owner game code; private owner-only storage.\nThese are unchanged diagnostic binaries with debug-server capability. Do not expose their debug port.\nThis is not a no-listener user release or a standalone PortMaster installation.\nNo dependencies, game/disc/ROM, BIOS, save/card/PST, generated C or assets are bundled.\nRestore approved dependencies/framework and matching private owner inputs separately.\n\nImplemented common scope: positive/critical numbers and HP; miss masks; hit-zero;\nordinary non-counter/defend/evasion-response singles; single/counter lethal; primary\nlethal counter HP-impact suppression while original calculation/resource commit remains.\nUnknown special/link/recipient and unsupported continuation paths remain outside verified skip scope.\nSee VERIFICATION.json for bounded checks and retained differences. QEMU is not handheld proof.\nAudio listening is deferred. No general all-RAM/RNG/campaign equivalence is claimed.\nThis milestone is preserved before remaining work resumes; user verification is not requested.\n'''
 def enc(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
 members={'bin/x86_64/'+xb.name:xb.read_bytes(),'bin/aarch64/'+ab.name:ab.read_bytes(),
  'README.txt':readme.encode(),'SOURCE_MANIFEST.json':enc(source),'DEPENDENCIES.json':enc(dep),'VERIFICATION.json':enc(verification)}
 manifest={'schema':'srw3-v17-private-fixed-checkpoint-v1','source_commit':a.source_commit,'not_standalone':True,'debug_capable':True,
  'binary_sha256':{'x86_64':XHASH,'aarch64':ah},'files':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'mode':493 if n.startswith('bin/') else 420}for n,b in members.items()}}
 members['MANIFEST.json']=enc(manifest)
 require(len(members)==7, 'exact member count')
 out.mkdir();archive=out/NAME
 with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for n,b in sorted(members.items()):
   info=zipfile.ZipInfo(n,(2026,10,24,0,0,0));info.create_system=3;info.compress_type=zipfile.ZIP_DEFLATED
   info.external_attr=(stat.S_IFREG|(0o755 if n.startswith('bin/')else 0o644))<<16
   z.writestr(info,b)
 with zipfile.ZipFile(archive)as z:
  require(z.testzip() is None,'ZIP CRC failure');require(set(z.namelist())==set(members) and len(z.namelist())==len(members),'member allowlist failure')
  for n,b in members.items():require(z.read(n)==b,'archive byte mismatch '+n)
 require(sha(xb)==XHASH and sha(ab)==ah,'binary changed during assembly')
 result={'archive':str(archive.relative_to(R)),'bytes':archive.stat().st_size,'sha256':sha(archive),'source_commit':a.source_commit,
  'binary_sha256':{'x86_64':XHASH,'aarch64':ah},'members':len(members),'all_bytes_and_crc_verified':True,'binaries_unchanged':True,'uploaded':False}
 (out/'ASSEMBLY.json').write_bytes(enc(result)); require(read(out/'ASSEMBLY.json')==result,'receipt readback failure');print(json.dumps(result))
if __name__=='__main__':main()
