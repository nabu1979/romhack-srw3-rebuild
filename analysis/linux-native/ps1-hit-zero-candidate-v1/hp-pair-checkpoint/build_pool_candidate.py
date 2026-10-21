from pathlib import Path
import json,shlex,subprocess,hashlib
c=Path(__file__).resolve().parent;r=c.parents[1];b=r/'build/runtime-v8-restored';entries=json.loads((b/'compile_commands.json').read_text());repl={}
old=b/'SRW3_UI_private_recovery';oldhash=hashlib.sha256(old.read_bytes()).hexdigest()
subprocess.run(['python',str(c/'prepare_sound_attestation.py')],check=True)
for name in ['native_bridge.cpp','presentation.cpp','SLPS_025.30_full_116.c']:
 source=(r/'private/project/generated'/name) if name.endswith('.c') else (r/'public/ps1-map-presentation-v1'/name)
 e=next(e for e in entries if e['file']==str(source));args=shlex.split(e['command']);new=c/(name+'.o');args[args.index('-o')+1]=str(new);args[-1]=str(c/'generated'/name) if name.endswith('.c') else str(c/name)
 if name.endswith('.c'):args.extend(['-I',str(r/'private/project/generated')])
 print('compile candidate',name,flush=True);subprocess.run(args,cwd=b,check=True);repl[e['output']]=str(new)
raw=(c/'original-link-command.txt').read_text();parts=raw.split('&&');link=next(p.strip() for p in parts if p.strip().startswith('/usr/bin/c++ '));args=shlex.split(link)
args=[repl.get(a,a) for a in args];args=[('-Wl,--dependency-file='+str(c/'link.d'))if a.startswith('-Wl,--dependency-file=')else a for a in args]
out=b/'SRW3_UI_hit_zero_pool_candidate';args[args.index('-o')+1]=str(out)
print('link separate candidate',flush=True);subprocess.run(args,cwd=b,check=True)
assert hashlib.sha256(old.read_bytes()).hexdigest()==oldhash
m={'candidate':str(out.relative_to(r)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'baseline_unchanged_sha256':oldhash,'recompiled_sources':list(repl),'unchanged_runtime_game_objects_reused':True,'runtime_zero_validation':False,'audio_output_validation':False};(c/'POOL_BUILD.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m))
