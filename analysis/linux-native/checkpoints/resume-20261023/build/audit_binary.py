"""Static recovered native build audit; never launches the game."""
from pathlib import Path
import hashlib,json,subprocess,os,re,argparse
ap=argparse.ArgumentParser();ap.add_argument('--binary',default='SRW3_UI_x86_v4_recovered_candidate');a=ap.parse_args()
R=Path(__file__).resolve().parents[2];B=R/'build/runtime-v4-fresh';X=B/a.binary
assert X.parent==B and X.name in {'SRW3_UI_x86_v4_recovered_candidate','SRW3_UI_x86_v4_depth_diagnostic','SRW3_UI_x86_v5_hayato_candidate'}
prefix='' if a.binary=='SRW3_UI_x86_v4_recovered_candidate' else a.binary+'-'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):return subprocess.check_output(args,text=True)
assert X.is_file()
header=run(['readelf','-h',str(X)]);dynamic=run(['readelf','-d',str(X)]);symbols=run(['nm','--defined-only',str(X)])
assert 'Advanced Micro Devices X86-64' in header
hooks={}
for name in ['srw_native_skip_note','srw_native_skip_confirm','srw_native_skip_player_confirm','srw_native_skip_branch','srw_map_sound_block','srw_map_before_dispatch','srw_map_after_return']:
 hits=[l for l in symbols.splitlines() if l.split()[-1]==name];assert len(hits)==1,(name,hits);hooks[name]=hits[0]
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(R/'private/recovered-host-tools/sysroot/usr/lib/x86_64-linux-gnu')
ldd=subprocess.check_output(['ldd',str(X)],env=env,text=True);assert 'not found' not in ldd
resolved={}
for line in ldd.splitlines():
 m=re.search(r'=> (/\S+) ',line)
 if m:
  p=Path(m.group(1)).resolve();resolved[line.split()[0]]={'path':str(p),'sha256':sha(p)}
for lib in ['libSDL2-2.0.so.0','libwebp.so.7']:
 assert lib in resolved and '/private/recovered-host-tools/sysroot/' in resolved[lib]['path'],lib
prep=json.loads((R/'private/project-x86-v4/PREPARATION.json').read_text())
for group in ['inputs','outputs']:
 for rel,digest in prep[group].items():assert sha((R if group=='inputs' else R/'private/project-x86-v4')/rel)==digest,(group,rel)
companion=X.with_suffix('.execution.json');assert companion.read_bytes()==(B/'psx_execution/SRW3_UI_Native_Prototype/manifest.json').read_bytes()
for name,data in [('elf-header.txt',header),('elf-dynamic.txt',dynamic),('elf-ldd.txt',ldd),('elf-hook-symbols.txt',json.dumps(hooks,indent=2))]:(B/(prefix+name)).write_text(data)
result={'status':'static build audit passed; game not launched','binary':str(X.relative_to(R)),'size':X.stat().st_size,'sha256':sha(X),'machine':'x86_64','source_input_hashes_unchanged':len(prep['inputs']),'prepared_output_hashes_unchanged':len(prep['outputs']),'unique_hook_symbols':hooks,'resolved_libraries':resolved,'execution_companion':{'path':str(companion.relative_to(R)),'sha256':sha(companion)},'limits':['host system baseline libraries are used alongside verified local SDL/WebP; not fully sysroot-isolated','no actual game/runtime verification from this build audit','old binary hash equality is not expected from fresh compiler/source configuration']}
(B/(prefix+'BINARY_AUDIT.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
