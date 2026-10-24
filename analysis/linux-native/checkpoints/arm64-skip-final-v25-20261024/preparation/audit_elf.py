"""Inspect the private ARM ELF and target dependency closure without executing game code."""
from pathlib import Path
import subprocess,json,re,hashlib,argparse
R=Path(__file__).resolve().parents[2];B=R/'build/arm64-v25';T=R/'private/arm64-v4-tooling/target';ap=argparse.ArgumentParser();ap.add_argument('--owner',action='store_true');args=ap.parse_args();binary=(R/'private/arm64-v25-owner-build/SRW3_ARM64_v25_owner_trial')if args.owner else B/'SRW3_ARM64_v25_internal_candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(*a):return subprocess.check_output(a,text=True)
def inspect(p):
 h=cmd('readelf','-h',str(p));assert 'AArch64'in h and 'ELF64'in h,str(p)
 d=cmd('readelf','-d',str(p));needed=re.findall(r'\(NEEDED\).*?\[(.*?)\]',d);rpaths=re.findall(r'\((?:RPATH|RUNPATH)\).*?\[(.*?)\]',d)
 v=cmd('readelf','--version-info',str(p));v=v.split('Version needs section',1)[1]if 'Version needs section'in v else''
 versions=sorted(set(re.findall(r'Name: ((?:GLIBCXX|GLIBC|CXXABI)_[0-9.]+)',v)))
 return {'path':str(p.relative_to(R)),'sha256':sha(p),'needed':needed,'rpaths':rpaths,'required_versions':versions}
dirs=[T/'usr/lib/aarch64-linux-gnu',T/'lib/aarch64-linux-gnu',T/'lib'];todo=[binary];done={}
while todo:
 p=todo.pop().resolve()
 if str(p)in done:continue
 a=inspect(p);done[str(p)]=a
 for group in a['rpaths']:
  for item in group.split(':'):
   assert item.startswith('$ORIGIN') or (item.startswith('/') and (Path(item).resolve()==T or T in Path(item).resolve().parents)), 'unexpected rpath '+item
 for n in a['needed']:
  matches=[x/n for x in dirs if (x/n).is_file()];assert matches,'unresolved '+n
  q=matches[0].resolve();assert T in q.parents;todo.append(q)
interp=(T/'lib/ld-linux-aarch64.so.1').resolve();assert T in interp.parents;inspect(interp)
ph=cmd('readelf','-l',str(binary));assert 'Requesting program interpreter: /lib/ld-linux-aarch64.so.1'in ph
symbols=cmd('nm','--defined-only',str(binary));required=['srw_map_sound_block','srw_map_before_dispatch','srw_map_after_return','srw_native_skip_note','srw_native_skip_confirm','srw_native_skip_player_confirm','srw_native_skip_branch']
for n in required:assert sum(line.endswith(' T '+n)for line in symbols.splitlines())==1,n
undef=cmd('nm','-u',str(binary));assert not any(n in undef for n in required)
versions={}
for prefix in ['GLIBC_','GLIBCXX_','CXXABI_']:
 vals=[v for a in done.values()for v in a['required_versions']if v.startswith(prefix)]
 versions[prefix]=max(vals,key=lambda x:tuple(map(int,x[len(prefix):].split('.'))))if vals else None
report={'schema':'arm64-v25-private-elf-audit-v1','architecture':'AArch64','class':'ELF64','binary_sha256':sha(binary),'interpreter':'/lib/ld-linux-aarch64.so.1','custom_symbols_exact_once':required,'max_required_versions':versions,'closure':list(done.values()),'private_rpath_present':any(x['rpaths']for x in done.values()),'game_execution':False,'physical_device_tested':False}
((binary.parent if args.owner else B)/'ELF_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='closure'}));print('closure objects',len(done))
