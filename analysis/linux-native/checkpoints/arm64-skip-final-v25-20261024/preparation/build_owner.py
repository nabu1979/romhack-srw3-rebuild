#!/usr/bin/env python3
"""After diagnostic validation: private one-TU owner variant; no game execution.
Run under arm64-v4-tooling/env.sh with --diagnostic-sha256 VERIFIED_SHA.
Never invokes a shell, Ninja build, or original post-build commands.
"""
import argparse, hashlib, json, pathlib, shlex, shutil, subprocess

R = pathlib.Path(__file__).resolve().parents[2]
B = R / 'build/arm64-v17'
O = R / 'private/arm64-v25-owner-build'
S = R / 'private/skip-recovery-v1/runtime/main.cpp'
D = R / 'build/arm64-v25/SRW3_ARM64_v25_internal_candidate'
N = R / 'private/recovered-host-tools/sysroot/usr/bin/ninja'
T = R / 'private/arm64-v4-tooling'
OLD = '        debug_server_init(debug_port);\n        host_sampler_start();   /* this is the emulation thread */'
NEW = '        /* Owner-only trial: omit diagnostic TCP and sampler startup. */\n        (void)debug_port;'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def resolve(p):
    p = pathlib.Path(p)
    return (p if p.is_absolute() else B / p).resolve(strict=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--diagnostic-sha256', required=True)
    args = ap.parse_args()
    assert len(args.diagnostic_sha256) == 64 and all(c in '0123456789abcdef' for c in args.diagnostic_sha256)
    assert D.is_file() and sha(D) == args.diagnostic_sha256
    assert not O.exists(), 'Owner variant destination must be fresh; inspect failed output rather than overwrite'
    assert (B / 'COMPILE_AUDIT.json').is_file()
    db = json.loads((B / 'compile_commands.json').read_text())
    rows = [x for x in db if pathlib.Path(x['file']).resolve() == S.resolve()]
    assert len(rows) == 1
    row = rows[0]
    assert pathlib.Path(row['directory']).resolve() == B.resolve()
    cc = shlex.split(row['command'])
    assert cc.count('-c') == cc.count('-o') == 1
    assert resolve(cc[cc.index('-c') + 1]) == S.resolve()
    old_obj = cc[cc.index('-o') + 1]
    compiler = T / 'toolchain/usr/bin/aarch64-linux-gnu-g++-10'
    assert pathlib.Path(cc[0]) == compiler and compiler.is_file()
    assert '--sysroot=' + str(T / 'target') in cc
    assert '-DPSX_ENABLE_OPENGL=0' in cc and '-DPSX_NO_DEBUG_TOOLS' not in cc
    assert '-I' + str(S.parent) in cc, 'Quoted main includes must still resolve original header directory'
    # Read Ninja's expanded actual link, but do not execute its shell/post-build.
    raw = subprocess.check_output([str(N), '-C', str(B), '-t', 'commands', 'SRW3_UI_Native_Prototype'], text=True)
    matches = []
    for line in raw.splitlines():
        tokens = shlex.split(line)
        groups = [[]]
        for token in tokens:
            if token == '&&': groups.append([])
            else: groups[-1].append(token)
        for group in groups:
            if group and group[0] == str(compiler) and '-o' in group and group[group.index('-o')+1] == 'SRW3_ARM64_v17_internal_candidate':
                matches.append(group)
    assert len(matches) == 1, 'Expected exactly one direct compiler link; unsupported format fails closed'
    link = matches[0]
    assert not any(x.startswith('@') or x in (';', '|', '||', '>', '2>') for x in cc + link), 'Response/shell formats not supported'
    assert link.count(old_obj) == 1 and link.count('-o') == 1
    assert '--sysroot=' + str(T / 'target') in link
    final_build = json.loads((R/'private/arm64-v25-build/BUILD.json').read_text())
    assert final_build['sha256'] == args.diagnostic_sha256
    assert final_build['rebuilt_tus'] == ['native_bridge', 'presentation']
    for name in ('native_bridge', 'presentation'):
        old = f'CMakeFiles/SRW3_UI_Native_Prototype.dir/candidate/{name}.cpp.o'
        assert link.count(old) == 1
        link[link.index(old)] = str(R/'private/arm64-v25-build'/(name+'.cpp.o'))
    linked = [resolve(x) for x in link[1:] if x.endswith(('.o', '.a', '.so'))]
    assert resolve(old_obj) in linked and all(p.is_file() for p in linked)
    for p in linked:
        assert p.is_relative_to(B.resolve()) or p.is_relative_to((T/'target').resolve()) or p.is_relative_to((R/'private/arm64-v25-build').resolve()), p
    text = S.read_text()
    assert text.count(OLD) == 1 and NEW not in text
    patched = text.replace(OLD, NEW)
    assert patched.replace(NEW, OLD) == text
    profile = B / 'psx_execution/SRW3_UI_Native_Prototype/manifest.json'
    execution = pathlib.Path(str(D) + '.execution.json')
    assert profile.read_bytes() == execution.read_bytes()
    protected = set(linked + [D, S, profile, execution, B/'compile_commands.json', B/'build.ninja', B/'CMakeFiles/rules.ninja', B/'COMPILE_AUDIT.json'])
    before = {str(p): sha(p) for p in sorted(protected)}
    O.mkdir()
    source = O/'main.cpp'; source.write_text(patched)
    obj = O/'main.cpp.o'; out = O/'SRW3_ARM64_v25_owner_trial'
    cc[cc.index('-c') + 1] = str(source)
    cc[cc.index('-o') + 1] = str(obj)
    # compile_commands normally has no dependency emission; keep any such files isolated.
    for opt in ('-MF', '-MT', '-MQ'):
        if opt in cc:
            assert cc.count(opt) == 1
            cc[cc.index(opt)+1] = str(O/'main.cpp.d') if opt == '-MF' else str(obj)
    link[link.index(old_obj)] = str(obj)
    link[link.index('-o')+1] = str(out)
    for i,x in enumerate(link):
        if x.startswith('-Wl,--dependency-file='): link[i] = '-Wl,--dependency-file='+str(O/'link.d')
    plan = {'compile': cc, 'link': link, 'original_hashes': before, 'changed_translation_units': 1,
            'change': 'Remove only debug_server_init and host_sampler_start calls in copied main',
            'source_inverse_equal': True, 'original_object_count': sum(str(p).endswith('.o') for p in linked),
            'post_build_commands_executed': False, 'game_executed': False}
    (O/'BUILD_PLAN.json').write_text(json.dumps(plan, indent=2)+'\n')
    try:
        with (O/'build.log').open('w') as log:
            for command in (cc, link):
                subprocess.run(command, cwd=B, stdout=log, stderr=subprocess.STDOUT, check=True)
    finally:
        unchanged = {p: sha(pathlib.Path(p)) == v for p,v in before.items()}
        (O/'ORIGINALS_CHECK.json').write_text(json.dumps(unchanged, indent=2)+'\n')
        assert all(unchanged.values()), 'Protected source/object/binary changed; do not use owner output'
    shutil.copyfile(profile, pathlib.Path(str(out)+'.execution.json'))
    companions = {}
    for directory in ('bios','assets','psx_execution'):
        shutil.copytree(B/directory, O/directory)
        for p in (O/directory).rglob('*'):
            if p.is_file():
                assert sha(p)==sha(B/p.relative_to(O))
                companions[str(p.relative_to(O))]=sha(p)
    (O/'COMPANION_FILES.json').write_text(json.dumps(companions,indent=2)+'\n')
    result = {**plan, 'binary_sha256':sha(out), 'binary_bytes':out.stat().st_size,
              'patched_source_sha256':sha(source), 'owner_object_sha256':sha(obj),
              'all_originals_unchanged':True, 'listener_absence_runtime_verified':False,
              'runtime_smoke_passed':False, 'physical_device_tested':False}
    (O/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({'output':str(out),'sha256':sha(out),'originals_unchanged':True}))

if __name__ == '__main__': main()
