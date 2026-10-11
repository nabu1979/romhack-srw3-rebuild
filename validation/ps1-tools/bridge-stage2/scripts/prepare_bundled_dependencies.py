# SPDX-License-Identifier: MIT
"""Use only the already-approved Ghidra bundle. No download or package install."""
import os,pathlib,zipfile
root=pathlib.Path(__file__).resolve().parents[1]
ghidra=pathlib.Path(os.environ['GHIDRA_HOME']).resolve()
wheel=ghidra/'Ghidra/Debug/Debugger-rmi-trace/pypkg/dist/protobuf-6.31.0-py3-none-any.whl'
assert wheel.is_file(), 'Expected bundled protobuf 6.31.0 wheel is missing'
dest=root/'python-deps'
with zipfile.ZipFile(wheel) as z:
    for name in z.namelist():
        if not (dest/name).resolve().is_relative_to(dest.resolve()):
            raise ValueError('Unexpected unsafe wheel path')
    z.extractall(dest)
print('Prepared only bundled protobuf for the local probe')
