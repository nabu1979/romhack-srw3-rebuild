"""Prepare an isolated cross-link project from the accepted native prototype.
Does not regenerate game C, run target code, or change original input/save data.
"""
from pathlib import Path
base = Path(__file__).resolve().parents[1]
source = base / 'private/project'
target = base / 'private/project-aarch64'
target.mkdir(exist_ok=True)
runtime_root = base / 'private/aarch64-runtime-root'
lib_alias = runtime_root / 'lib'
if not lib_alias.exists():
    lib_alias.symlink_to('usr/lib', target_is_directory=True)
s = (source / 'CMakeLists.txt').read_text()
s = s.replace(str(base / 'sysroot/usr'), str(runtime_root / 'usr'))
s = s.replace('/lib/x86_64-linux-gnu/libwebpdecoder.so.3', '/lib/aarch64-linux-gnu/libwebpdecoder.so.3')
needle = 'project(srw3-native-prototype LANGUAGES C CXX)'
assert needle in s
s = s.replace(needle, needle + '\ninclude_directories(SYSTEM "' + str(runtime_root / 'usr/include/aarch64-linux-gnu') + '")')
assert '/lib/x86_64-linux-gnu/' not in s
(target / 'CMakeLists.txt').write_text(s)
for name in ('generated', 'disc', 'licenses'):
    destination = target / name
    expected = source / name
    if destination.exists():
        assert destination.is_symlink() and destination.resolve() == expected.resolve()
    else:
        destination.symlink_to(expected, target_is_directory=True)
config = target / 'game.toml'
if not config.exists():
    config.write_bytes((source / 'game.toml').read_bytes())
print('Prepared separate aarch64 project; existing game.toml preserved.')
