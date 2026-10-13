if not __debug__:
    raise SystemExit('This verification/build helper must not run with Python optimization enabled')
from pathlib import Path
import datetime,hashlib,json,subprocess
root=Path(__file__).resolve().parent
for command in [
 ['python3','verify-source-contract.py'],
 ['python3','verify-incremental.py','actual'],
 ['python3','verify-elf-closure.py','upstream/pcsx-redux','control'],
 ['python3','verify-elf-closure.py','getter-source/pcsx-redux','getter']]:
 subprocess.run(command,cwd=root,check=True,stdout=subprocess.DEVNULL)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
binaries={}
for kind,directory in [('control','upstream'),('getter','getter-source')]:
 source_binary=root/directory/'pcsx-redux';copy=root/'binaries'/f'pcsx-redux-{kind}'
 source_hash=sha(source_binary)
 if source_hash!=sha(copy):raise RuntimeError('Binary copy mismatch: '+kind)
 binaries[kind]={'path':str(source_binary),'preserved_copy':str(copy),'sha256':source_hash,'size':source_binary.stat().st_size}
 if subprocess.check_output(['git','-C',str(root/directory),'rev-parse','HEAD'],text=True).strip()!='9272f4405b38affe1cf0a866691f43e628cb4a99':raise RuntimeError('Wrong parent commit')
patch=subprocess.check_output(['git','-C',str(root/'getter-source'),'diff'])
if hashlib.sha256(patch).hexdigest()!=sha(root/'getter-only.patch'):raise RuntimeError('Getter patch changed')
packages=json.loads((root/'dependencies/selected-packages.json').read_text())
for package in packages:
 path=root/'dependencies/debs'/Path(package['Filename']).name
 if sha(path)!=package['SHA256']:raise RuntimeError('Debian package hash changed: '+package['Package'])
source=json.loads((root/'source-contract.json').read_text())
incremental=json.loads((root/'incremental-actual-verification.json').read_text())
if binaries['control']['sha256']!=incremental['control_binary_sha256'] or binaries['getter']['sha256']!=incremental['getter_binary_sha256']:raise RuntimeError('Incremental receipt mismatch')
manifest={
 'status':'build_complete_static_checks_pass',
 'completed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'official_source':'https://github.com/grumpycoders/pcsx-redux',
 'commit':source['commit'],
 'patch_sha256':source['getter_patch_sha256'],
 'changed_files':source['changed_files'],'insertions':6,'removals':0,
 'lua_api':'PCSX.GPU.getReadFifoSize()',
 'lua_result':'nonnegative integral number of unread bytes, zero included; runtime callers must fail closed on errors',
 'binaries':binaries,
 'library_dir':str(root/'dependencies/sysroot/usr/lib/x86_64-linux-gnu'),
 'toolchain':'GCC/G++ Debian14.2.0-19, official Release -O3/-g/C++23; identical for control/getter',
 'build_recipe':'build-pair.sh',
 'strategy':'unmodified control build followed by verified incremental getter build; not two independent clean builds',
 'copied_control_objects':len(incremental['expected_rebuilt_objects'])+len(incremental['shared_object_hashes']),
 'recompiled_getter_objects':len(incremental['observed_compile_objects']),
 'byte_identical_shared_objects':len(incremental['shared_object_hashes']),
 'debian_packages':len(packages),
 'debian_package_manifest':'dependencies/selected-packages.json',
 'debian_authentication':'InRelease verified with sqv and existing Debian archive keyring; package index and all package SHA256 checked',
 'source_files_verified':source['source_file_count'],
 'populated_pinned_dependencies':source['populated_pinned_dependencies'],
 'protected_inputs':source['protected_inputs'],
 'emulator_execution_by_build_worker':False,
 'system_wide_installations':False,'system_or_permission_changes':False,
 'runtime_validation':'Not claimed by this build report. Parent/fixture worker must verify API non-destruction, exact FIFO/DMA behavior, pre-SW pause, and negative cases on the exact hashes.',
 'game_restart':'Not authorized or performed by this build task.',
 'distribution_reproduction':'Not bit-identical to build396: its GCC15.2.0/SDL3.4.8/static libstdc++ differs; the same-local-toolchain control separates these differences from getter-only changes.'
}
(root/'build-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
