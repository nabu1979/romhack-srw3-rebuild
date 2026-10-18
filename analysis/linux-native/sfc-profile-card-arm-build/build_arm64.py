#!/usr/bin/env python3
"""Private ARM64 shared Session/card cross-build. Never executes the target.

Uses the existing approved GCC10/sysroot and ARM O2 objects. No downloads,
package changes, CMake regeneration, input writes or publication are performed.
"""
# Private prototype additions; no new license grant.
# Existing dependency notices and earlier versions retain their own terms.
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, hashlib, json, os, shlex, shutil, subprocess, time

ROOT = Path(__file__).resolve().parents[2]
ARM = ROOT / 'private/owned-visual-arm64-o2-v1'
NATIVE = ROOT / 'private/sfc-profile-card-native-o2-v1'
CWD = ROOT / 'private/project-bullseye/build'
ARM_SHA = '5e232aec923af952aa8a12df7685cacede7d13e90d210169e016dd7d18d268df'
NATIVE_SHA = 'c7c54b37da56f0566e5a74038c18f8722dbd5846295a5e95c38069285d1e1f04'
NORMAL_SHA = 'f71379cf424d2951fc3558c46090d8b8fc24226e87a3f03aae095f760e1f47a9'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def require(value, message):
    if not value:
        raise ValueError(message)

def read(path):
    return json.loads(Path(path).read_text())

def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n')

def source_key(source):
    if '/public/' in source:
        return 'public/' + source.split('/public/')[-1]
    for part in ('runtime/', 'recompiler/'):
        if '/' + part in source:
            return part + source.split('/' + part)[-1]
    name = Path(source).name
    if name in ('main.cpp', 'boot_state.c', 'savestate.c'):
        return 'runtime/src/' + name
    return name

def clean(command):
    result = []; i = 0
    while i < len(command):
        token = command[i]
        if token in ('-c', '-o', '-MF', '-MT', '-MQ'):
            i += 2
        elif token in ('-MD', '-MMD', '-MP') or token.startswith(('-O', '-g')):
            i += 1
        else:
            result.append(token); i += 1
    return result

def dependencies(path):
    text = Path(path).read_text().replace('\\\n', '')
    values = shlex.split(text.split(':', 1)[1])
    return {(Path(p) if Path(p).is_absolute() else CWD / p).resolve() for p in values}

def verify(hashes):
    for name, expected in hashes.items():
        require(sha(name) == expected, 'Protected input changed: ' + name)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); out = args.output.absolute()
    require(out == out.resolve() and ROOT / 'private' in out.parents and not out.exists(),
            'An absent private output directory is required')
    ap = read(ARM / 'build-plan.json'); am = read(ARM / 'object-map.json')
    xp = read(NATIVE / 'build-plan.json'); xm = read(NATIVE / 'object-map.json')
    bm = {r['key']: r for r in am}
    desired = {source_key(r['source']): r for r in xm}
    require(len(bm) == 460 and len(desired) == len(xm) == 470, 'Object map identity/uniqueness')
    protected = {str(ARM / 'SRW3_UI_Native_Prototype'): ARM_SHA,
                 str(NATIVE / 'SRW3_UI_Native_Prototype'): NATIVE_SHA,
                 str(CWD / 'SRW3_UI_Native_Prototype'): NORMAL_SHA}
    for group in ('source_hashes', 'protected'):
        protected.update(xp[group])
    for root in (ARM, NATIVE):
        for name in ('build-plan.json', 'object-map.json', 'build-validation.json'):
            protected[str(root / name)] = sha(root / name)
    # A current reviewed component pin includes header-only dependencies too.
    pins = ROOT / 'public/sfc-profile-rifle-adapter/dependency_pins.json'
    protected[str(pins)] = sha(pins)
    for relative, digest in read(pins)['files'].items():
        protected[str(ROOT / 'public' / relative)] = digest
    for r in am + xm:
        protected[r['object']] = r['object_sha256']
    for r in am:
        protected[r['source']] = r['source_sha256']
    # Existing ARM runtime interfaces are exactly the current visual-wait ones.
    old_headers = ARM / 'source-snapshot/runtime/include'
    runtime_headers = ROOT / 'private/psxrecomp-visual-wait-v3/runtime/include'
    for f in old_headers.rglob('*'):
        if f.is_file():
            newer = runtime_headers / f.relative_to(old_headers)
            require(newer.is_file() and f.read_bytes() == newer.read_bytes(), 'Runtime header ABI drift')
            protected[str(f)] = sha(f); protected[str(newer)] = sha(newer)
    # Compile all 21 SFC/scene components, including six byte-identical sources,
    # to avoid reusing an object that consumed the previous resolution header.
    compile_keys = [k for k, r in desired.items() if k not in bm
        or sha(r['source']) != bm[k]['source_sha256']
        or k.startswith(('public/sfc-', 'public/scene1-'))]
    removed = sorted(set(bm) - set(desired))
    require(len(compile_keys) == 29 and len(removed) == 4, 'Unexpected frozen object delta')
    # Preserve and verify actual dependencies of every reused object.
    ancestry = read(ROOT / 'private/lethal-native-arm64-v3-o2/build-plan.json')
    object_deps = {}
    for r in ancestry['baseline_records'] + ancestry['reused_o2_records']:
        obj = r.get('new_object', r.get('object'))
        object_deps[obj] = r.get('new_dependency_hashes', r.get('dependency_sha256', {}))
    for name, values in read(ARM / 'dependency-validation.json')['dependencies'].items():
        object_deps[str(ARM / 'objects' / name.removesuffix('.d'))] = values
    reused_deps = {}
    for k in desired:
        if k not in compile_keys:
            require(bm[k]['object'] in object_deps, 'Missing ARM object dependency evidence')
            reused_deps.update(object_deps[bm[k]['object']])
    protected.update(reused_deps)
    for name in ('assets', 'bios', 'mods', 'psx_execution'):
        for f in (NATIVE / name).rglob('*'):
            if f.is_file(): protected[str(f)] = sha(f)
    for name in ('game.toml', 'input.ini', 'SRW3_UI_Native_Prototype.execution.json'):
        protected[str(NATIVE / name)] = sha(NATIVE / name)
    protected[str(Path(__file__).resolve())] = sha(__file__)
    verify(protected)
    db = read(CWD / 'compile_commands.json')
    dbm = {source_key(r['file']): r for r in db}
    main_record = dbm['runtime/src/main.cpp']
    includes = [ROOT / 'private/psxrecomp-visual-wait-v2/runtime/src', runtime_headers,
                ROOT / 'private/sfc-gundam-rifle-prepared004', ROOT / 'private/visual-game-admission-v3',
                ROOT / 'private/project/generated', ROOT / 'psxrecomp/runtime/src']
    includes += sorted({Path(r['source']).parent for r in xm if '/public/' in r['source']})
    includes += [ROOT / 'public/sfc-card-rng-lifecycle']
    commands = []; rows = []; mapped = {}
    for k, r in desired.items():
        if k not in compile_keys:
            rows.append(dict(key=k, source=r['source'], source_sha256=sha(r['source']),
                             object=bm[k]['object'], object_sha256=bm[k]['object_sha256'], action='reuse'))
            continue
        template = dbm.get(k, main_record)
        original = shlex.split(template['command']); command = clean(original)
        require('--sysroot=' + str(ROOT / 'private/bullseye-target-root') in command, 'Wrong sysroot')
        require(command[0].startswith(str(ROOT / 'private/bullseye-toolchain-root/usr/bin/')), 'Wrong compiler')
        command[1:1] = ['-I' + str(d) for d in includes]
        obj = out / 'objects' / f'delta{len(commands):02}.o'
        command += ['-O2', '-MD', '-MF', str(obj) + '.d', '-c', r['source'], '-o', str(obj)]
        require([v for v in command if v.startswith('-D')] == [v for v in original if v.startswith('-D')], 'Macro drift')
        commands.append(command); mapped[k] = str(obj)
        rows.append(dict(key=k, source=r['source'], source_sha256=sha(r['source']), object=str(obj), action='compile'))
    # Keep the exact desired x86 object ordering but only ARM object bytes.
    row_by_key = {r['key']: r for r in rows}
    xobj_to_key = {r['object']: source_key(r['source']) for r in xm}
    ordered = [row_by_key[xobj_to_key[t]]['object'] for t in xp['link_command'] if t in xobj_to_key]
    require(len(ordered) == len(set(ordered)) == 470, 'Object ordering/coverage')
    split = ap['link_command'].index('-o')
    prefix = [v for v in ap['link_command'][:split] if not v.endswith('.o')]
    tail = ap['link_command'][split + 2:]
    link = prefix + ordered + ['-o', str(out / 'SRW3_UI_Native_Prototype')] + tail
    for token in link:
        p = Path(token) if Path(token).is_absolute() else CWD / token
        if token.endswith(('.a', '.so')) and p.is_file(): protected[str(p)] = sha(p)
    for command in commands: protected[command[0]] = sha(command[0])
    out.mkdir(); (out / 'objects').mkdir()
    env = os.environ.copy(); env['LD_LIBRARY_PATH'] = ap['compiler_host_ld_library_path']
    for key in ('CPATH', 'C_INCLUDE_PATH', 'CPLUS_INCLUDE_PATH', 'LIBRARY_PATH', 'PKG_CONFIG_PATH'):
        env.pop(key, None)
    start = time.monotonic(); preflight = {}
    # Collect complete GCC target dependencies before generating object files.
    for i, command in enumerate(commands):
        target = out / 'objects' / f'delta{i:02}.pre.d'
        pre = clean(command) + ['-O2', '-M', '-MF', str(target), command[command.index('-c') + 1]]
        with (out / f'preflight-{i:02}.log').open('w') as log:
            subprocess.run(pre, cwd=CWD, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        preflight[str(target)] = {str(p): sha(p) for p in sorted(dependencies(target))}
        for p, digest in preflight[str(target)].items():
            require(Path(p).is_relative_to(ROOT), 'Dependency escaped isolated workspace: ' + p)
            if p in protected: require(protected[p] == digest, 'Dependency differs from pin: ' + p)
            protected[p] = digest
    plan = dict(schema='srw-profile-card-arm64-build-v1', base_binary_sha256=ARM_SHA,
                desired_x86_binary_sha256=NATIVE_SHA, normal_binary_sha256=NORMAL_SHA,
                compile_count=29, reused_objects=441, linked_objects=470, removed=removed,
                compile_commands=commands, link_command=link, object_map=rows,
                source_hashes={r['source']: r['source_sha256'] for r in rows},
                protected_hashes=protected, preflight_dependencies=preflight,
                compiler_host_ld_library_path=env['LD_LIBRARY_PATH'], optimization='O2',
                max_parallel_compiles=2, target_execution=False, test_bootstrap_only=True)
    dump(out / 'build-plan.json', plan); verify(protected)
    print('PLAN_READY compile=29 reuse=441 remove=4 total=470', flush=True)
    def compile_one(pair):
        i, command = pair
        with (out / f'compile-{i:02}.log').open('w') as log:
            subprocess.run(command, cwd=CWD, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        require(dependencies(out / 'objects' / f'delta{i:02}.o.d') ==
                dependencies(out / 'objects' / f'delta{i:02}.pre.d'), 'Actual/preflight dependency mismatch')
        print('COMPILED', i, Path(command[command.index('-c') + 1]).name, flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(compile_one, enumerate(commands)))
    verify(protected)
    with (out / 'link.log').open('w') as log:
        subprocess.run(link, cwd=CWD, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    verify(protected)
    for r in rows: r['object_sha256'] = sha(r['object'])
    dump(out / 'object-map.json', rows)
    for name in ('assets', 'bios', 'mods', 'psx_execution'):
        shutil.copytree(NATIVE / name, out / name)
    for name in ('game.toml', 'input.ini', 'SRW3_UI_Native_Prototype.execution.json'):
        shutil.copy2(NATIVE / name, out / name)
    binary = out / 'SRW3_UI_Native_Prototype'
    for flag, name in (('-h', 'elf-header.txt'), ('-V', 'elf-versions.txt'), ('-d', 'elf-dynamic.txt')):
        with (out / name).open('w') as log:
            subprocess.run(['readelf', flag, str(binary)], stdout=log, check=True)
    require('AArch64' in (out / 'elf-header.txt').read_text(), 'Wrong target machine')
    symbols = subprocess.check_output(['nm', str(binary)], text=True)
    exported = {line.split()[-1] for line in symbols.splitlines() if ' T ' in line}
    required = ['srw_sfc_card_before', 'srw_sfc_card_after', 'srw_sfc_profile_test_bootstrap',
                'srw_sfc_profile_lifetime', 'srw_sfc_profile_invalidate_progress']
    require(set(required) <= exported, 'Missing shared Session/card entry point')
    require(not any(s.startswith(('srw_sfc_owned_', 'srw_sfc_lethal_')) for s in exported), 'Obsolete owned hook remains')
    (out / 'symbols.txt').write_text(symbols)
    verify(protected)
    source_digest = hashlib.sha256(json.dumps(plan['source_hashes'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    result = dict(schema='srw-profile-card-arm64-build-validation-v1', architecture='aarch64',
                  binary_sha256=sha(binary), bytes=binary.stat().st_size, compile_count=29,
                  reused_objects=441, linked_objects=470, source_inventory_sha256=source_digest,
                  source_count=470, protected_input_count=len(protected), inputs_unchanged=True,
                  actual_dependencies_match_preflight=True, runtime_staging='independent directory/file copies from frozen x86 build',
                  required_symbols=required, base_binary_sha256=ARM_SHA, desired_x86_binary_sha256=NATIVE_SHA,
                  normal_binary_sha256=NORMAL_SHA, test_bootstrap_only=True, target_execution=False,
                  hardware_performance_measured=False, elapsed_seconds=round(time.monotonic() - start, 2))
    dump(out / 'build-validation.json', result); print('LINK_OK', json.dumps(result), flush=True)

if __name__ == '__main__':
    main()
