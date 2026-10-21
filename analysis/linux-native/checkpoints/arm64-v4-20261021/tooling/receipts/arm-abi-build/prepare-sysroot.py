#!/usr/bin/env python3
"""Relocate package absolute symlinks within private sysroot, stage built SDL.
Run only after the hash-verified baseline/extra package extraction and SDL build.
Does not install packages on host, run package scripts or distribute glibc.
"""
import os,shutil,json
from pathlib import Path
base=Path(__file__).resolve().parents[2];root=base/'private/bullseye-target-root';src=base/'private/bullseye-sdl-install'
for p in root.rglob('*'):
 if p.is_symlink():
  v=os.readlink(p)
  if v.startswith('/') and (root/v.lstrip('/')).exists():
   relative=os.path.relpath(root/v.lstrip('/'),p.parent);p.unlink();p.symlink_to(relative)
if not (src/'usr/lib/aarch64-linux-gnu/libSDL2-2.0.so.0.3200.4').is_file():
 raise SystemExit('Build and DESTDIR-install SDL first. Symlinks have been relocated.')
# copytree preserves symlinks but cannot replace existing different links;
# remove only exact destination symlinks present in the owned overlay.
for p in src.rglob('*'):
 q=root/p.relative_to(src)
 if p.is_symlink() and q.is_symlink():q.unlink()
shutil.copytree(src,root,symlinks=True,dirs_exist_ok=True)
print('Isolated SDL overlay staged.')

