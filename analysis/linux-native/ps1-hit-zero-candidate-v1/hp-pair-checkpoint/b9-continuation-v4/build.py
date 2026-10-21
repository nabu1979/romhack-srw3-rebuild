from pathlib import Path
import json,shlex,subprocess,hashlib
c=Path(__file__).resolve().parent;parent=c.parent;r=parent.parents[1];b=r/'build/runtime-v8-restored';entries=json.loads((b/'compile_commands.json').read_text());repl={}
keep=[b/'SRW3_UI_hit_zero_pool_candidate',b/'SRW3_UI_private_recovery',b/'SRW3_UI_b9_continuation_candidate',b/'SRW3_UI_b9_continuation_v2_candidate',b/'SRW3_UI_b9_continuation_v3_candidate'];hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in keep}
for name in ['native_bridge.cpp','presentation.cpp','SLPS_025.30_full_116.c','native_binding.cpp','native_source.cpp','no_animation.cpp']:
 source=(r/'private/project/generated'/name)if name.endswith('.c')else r/('public/ps1-native-no-animation-v1' if name=='no_animation.cpp' else 'public/ps1-map-presentation-v1')/name
 e=next(e for e in entries if e['file']==str(source));obj=parent/(name+'.o')
 if name in ['native_binding.cpp','native_bridge.cpp','native_source.cpp','no_animation.cpp']:
  args=shlex.split(e['command']);args[1:1]=['-I'+str(c),'-I'+str(parent)];obj=c/(name+'.o');args[args.index('-o')+1]=str(obj);args[-1]=str(c/name);subprocess.run(args,cwd=b,check=True)
 assert obj.exists();repl[e['output']]=str(obj)
parts=(parent/'original-link-command.txt').read_text().split('&&');args=shlex.split(next(x.strip()for x in parts if x.strip().startswith('/usr/bin/c++ ')));args=[repl.get(a,a)for a in args];args=[('-Wl,--dependency-file='+str(c/'link.d'))if a.startswith('-Wl,--dependency-file=')else a for a in args];out=b/'SRW3_UI_b9_continuation_v4_candidate';args[args.index('-o')+1]=str(out);subprocess.run(args,cwd=b,check=True)
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items());m={'candidate_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'unchanged':hashes,'semantic_change':'Host continuation contract only; original game unchanged','purpose':'Exact B9 callback/pop/replay lease; all other depth contracts preserved'};(c/'BUILD.json').write_text(json.dumps(m,indent=2)+'\n');print(m)
