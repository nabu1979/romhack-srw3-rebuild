#!/usr/bin/env python3
"""Private aarch64 SFC-owned relink; preserve the normal Bullseye build.

Reuses the verified normal ARM objects except two hash-pinned prepared shards.
Builds the 11 authored components with the normal GCC10/C++17/sysroot flags.
Does not run a game, modify the normal source/build, fetch software or publish.
"""
# SPDX-License-Identifier: MIT
import argparse, ast, hashlib, json, os, shlex, shutil, subprocess
from pathlib import Path

NORMAL_SHA256 = 'f71379cf424d2951fc3558c46090d8b8fc24226e87a3f03aae095f760e1f47a9'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def stage_runtime_inputs(normal, out):
    """Stage writable mod state privately; retain other existing asset links.

    A previous ARM run rejected the top-level mods symlink. A real copied tree
    both avoids that observed path and isolates future mod state from normal.
    No claim is made here about the underlying filesystem/QEMU cause.
    """
    staging={}
    for name in ('assets','bios','psx_execution'):
        if (normal/name).exists():
            (out/name).symlink_to(normal/name,target_is_directory=True)
            staging[name]='symlink to normal immutable assets'
    if (normal/'mods').exists():
        shutil.copytree(normal/'mods',out/'mods')
        staging['mods']='independent directory copy'
    for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):
        if (normal/name).is_file():
            (out/name).write_bytes((normal/name).read_bytes())
            staging[name]='independent file copy'
    return staging

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('prepared',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--execute',action='store_true')
    a=parser.parse_args()
    base=Path(__file__).resolve().parents[2]
    normal=base/'private/project-bullseye/build'
    baseline=normal/'SRW3_UI_Native_Prototype'
    prepared=a.prepared.resolve();out=a.output.resolve()
    if base/'private' not in out.parents or out.exists():
        raise ValueError('Output must be a new private directory')
    if base/'private' not in prepared.parents:
        raise ValueError('Prepared game-derived input must remain private')
    if sha(baseline)!=NORMAL_SHA256:
        raise ValueError('Normal ARM binary does not match the audited baseline')
    manifest_path=prepared/'manifest.json'
    manifest=json.loads(manifest_path.read_text())
    for number in (136,137):
        name=f'SLPS_025.30_full_{number}.c'
        if sha(prepared/name)!=manifest[f'patched_shard{number}_sha256']:
            raise ValueError('Prepared shard hash differs')
        if sha(normal.parent/'generated'/name)!=manifest[f'original_shard{number}_sha256']:
            raise ValueError('Normal generated shard hash differs')
    if sha(normal.parent/'generated/SLPS_025.30_dispatch.c')!=manifest['original_dispatch_sha256']:
        raise ValueError('Normal dispatch hash differs')
    # Read literal reviewed inventory without executing the preparation module.
    inventory_path=base/'public/sfc-owned-trial/prepare_owned_source.py'
    values={}
    for node in ast.parse(inventory_path.read_text()).body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in ('SOURCES','INCLUDES'):
                    values[target.id]=ast.literal_eval(node.value)
    if len(values.get('SOURCES',()))!=11:
        raise ValueError('Expected the reviewed 11-component inventory')
    db=json.loads((normal/'compile_commands.json').read_text())
    def record(suffix):
        hits=[r for r in db if r['file'].endswith(suffix)]
        if len(hits)!=1:raise ValueError('Ambiguous compile entry: '+suffix)
        return hits[0]
    allowed_compilers={str(base/'private/bullseye-toolchain-root/usr/bin'/name)
        for name in ('aarch64-linux-gnu-gcc-10','aarch64-linux-gnu-g++-10')}
    def compile_command(rec,source,obj,cpp=False):
        args=shlex.split(rec['command'])
        if args[0] not in allowed_compilers:raise ValueError('Unexpected compiler')
        if '--sysroot='+str(base/'private/bullseye-target-root') not in args:
            raise ValueError('Unexpected target sysroot')
        new=[];i=0
        while i<len(args):
            token=args[i]
            if token in ('-o','-MF','-MT','-MQ','-c'):i+=2;continue
            if token in ('-MD','-MMD','-MP'):i+=1;continue
            new.append(token);i+=1
        new += ['-I'+str(normal.parent/'generated')]
        new += ['-I'+str(base/'public'/d) for d in values['INCLUDES']]
        if cpp:new+=['-std=c++17']
        return new+['-MMD','-MF',str(obj.with_suffix('.d')),'-c',str(source),'-o',str(obj)]
    commands=[];replacements={}
    for number in (136,137):
        rec=record(f'SLPS_025.30_full_{number}.c')
        obj=out/f'shard{number}.o';args=shlex.split(rec['command'])
        replacements[args[args.index('-o')+1]]=str(obj)
        commands.append(compile_command(rec,prepared/f'SLPS_025.30_full_{number}.c',obj))
    main_rec=record('runtime/src/main.cpp');extras=[]
    for index,relative in enumerate(values['SOURCES']):
        source=(base/'public'/relative).resolve()
        if not source.is_file() or not source.is_relative_to(base/'public'):
            raise ValueError('Invalid authored source: '+relative)
        obj=out/f'component{index:02d}.o';extras.append(str(obj))
        commands.append(compile_command(main_rec,source,obj,True))
    # Query Ninja without invoking build rules, then retain only the linker argv.
    env=os.environ.copy()
    env['PATH']=str(base/'sysroot/usr/bin')+':'+str(base/'private/bullseye-toolchain-root/usr/bin')+':'+env.get('PATH','')
    env['LD_LIBRARY_PATH']=str(base/'private/bullseye-host-libs')+':'+str(base/'sysroot/usr/lib/x86_64-linux-gnu')
    for key in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','LIBRARY_PATH','PKG_CONFIG_PATH'):
        env.pop(key,None)
    lines=subprocess.check_output([str(base/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','commands','SRW3_UI_Native_Prototype'],env=env,text=True).splitlines()
    candidates=[p.strip() for line in lines for p in line.split('&&') if ' -o SRW3_UI_Native_Prototype ' in p]
    if len(candidates)!=1:raise ValueError('Ambiguous link command')
    link=shlex.split(candidates[0]);original_link=list(link)
    if link[0] not in allowed_compilers:raise ValueError('Unexpected linker driver')
    count=0
    for i,token in enumerate(link):
        if token in replacements:link[i]=replacements[token];count+=1
        if token.startswith('-Wl,--dependency-file='):
            link[i]='-Wl,--dependency-file='+str(out/'link.d')
    if count!=2:raise ValueError('Did not replace exactly two objects')
    link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
    link[1:1]=extras
    commands.append(link)
    source_paths={Path(c[c.index('-c')+1]) for c in commands[:-1]}
    source_paths.update((manifest_path,inventory_path,Path(__file__).resolve()))
    for directory in {Path(s).parent for s in values['SOURCES']}:
        for extension in ('*.hpp','*.h'):
            source_paths.update((base/'public'/directory).rglob(extension))
    source_hashes={str(p.relative_to(base)):sha(p) for p in sorted(source_paths)}
    inputs={baseline,normal/'compile_commands.json',normal/'build.ninja'}
    inputs.update(normal.parent/'generated'/f'SLPS_025.30_full_{n}.c' for n in (136,137))
    inputs.add(normal.parent/'generated/SLPS_025.30_dispatch.c')
    # Hash every original linked object/archive and explicit library input.
    for token in original_link[1:]:
        p=Path(token);p=p if p.is_absolute() else normal/p
        if token.endswith(('.o','.a','.so')) and p.is_file():inputs.add(p)
    original_hashes={str(p.relative_to(base)):sha(p) for p in sorted(inputs)}
    plan={'scope':'isolated aarch64 relink','compile_steps':len(commands)-1,
        'authored_components':len(extras),'replaced_objects':2,'output':str(out),
        'normal_binary_sha256':NORMAL_SHA256,'source_sha256':source_hashes,
        'original_linked_inputs_count':len(original_hashes),'game_run':False}
    if not a.execute:
        print(json.dumps(plan,indent=2));return
    out.mkdir()
    (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    with (out/'build.log').open('w') as log:
        for command in commands:
            log.write(shlex.join(command)+'\n');log.flush()
            subprocess.run(command,cwd=normal,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    if any(sha(base/p)!=digest for p,digest in original_hashes.items()):
        raise RuntimeError('Normal binary, linked object or source changed')
    if any(sha(base/p)!=digest for p,digest in source_hashes.items()):
        raise RuntimeError('Trial source changed during build')
    staging=stage_runtime_inputs(normal,out)
    binary=out/'SRW3_UI_Native_Prototype'
    header=subprocess.check_output(['readelf','-h',str(binary)],text=True)
    if 'AArch64' not in header:raise RuntimeError('Output is not AArch64')
    report={**plan,'source_sha256':source_hashes,'normal_inputs_sha256':original_hashes,
        'normal_binary_unchanged':True,'normal_inputs_unchanged':True,
        'trial_sha256':sha(binary),'trial_size_bytes':binary.stat().st_size,
        'machine':'AArch64','source_unchanged':True,'runtime_staging':staging,'game_run':False}
    (out/'build-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('trial_sha256','trial_size_bytes','machine','compile_steps','authored_components','replaced_objects','normal_binary_sha256','normal_binary_unchanged','normal_inputs_unchanged','source_unchanged','game_run')},indent=2))

if __name__=='__main__':main()
