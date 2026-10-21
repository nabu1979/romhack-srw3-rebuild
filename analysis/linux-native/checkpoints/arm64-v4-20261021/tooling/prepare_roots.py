"""Relocate verified isolated sysroot links; never alter host files."""
from pathlib import Path
import json,os
B=Path(__file__).resolve().parent
assert (B/'RESTORED.json').exists()
changes=[]
for name in ['target','toolchain']:
 root=B/name
 for p in root.rglob('*'):
  if not p.is_symlink():continue
  v=os.readlink(p)
  if v.startswith('/')and (root/v.lstrip('/')).exists():
   rel=os.path.relpath(root/v.lstrip('/'),p.parent);p.unlink();p.symlink_to(rel);changes.append({'path':str(p.relative_to(B)),'old':v,'new':rel})
# Native binutils support libraries only; never add extracted host libc to loader search.
h=B/'host-libs';h.mkdir(exist_ok=True)
for pattern in ['libbfd-*.so','libctf*.so*','libopcodes-*.so']:
 for p in (B/'toolchain/usr/lib/x86_64-linux-gnu').glob(pattern):
  q=h/p.name
  if not q.exists():q.symlink_to(os.path.relpath(p,q.parent))
# GNU linker scripts inside private target may use absolute /usr/lib references.
for p in [B/'target/usr/lib/aarch64-linux-gnu/libc.so',B/'target/usr/lib/aarch64-linux-gnu/libm.so']:
 if p.exists()and p.read_bytes().startswith(b'/* GNU ld script'):
  s=p.read_text()
  # Explicit sysroot prefix '=' is interpreted by GNU ld relative to --sysroot.
  import re
  s2=re.sub(r'(?<![=\w])(/(?:usr/)?lib/aarch64-linux-gnu/[^\s)]+)',r'=\1',s)
  if s2!=s:p.write_text(s2);changes.append({'path':str(p.relative_to(B)),'change':'sysroot-relative linker references'})
(B/'root-relocations.json').write_text(json.dumps(changes,indent=2)+'\n')
print('ROOTS_READY',len(changes))
# Only tool/input roots are executable/include/link search paths. Unrelated docs are not used.
for root in [B/'toolchain/usr/bin',B/'toolchain/usr/lib',B/'toolchain/usr/aarch64-linux-gnu',B/'target/usr/include',B/'target/usr/lib',B/'target/lib']:
 for p in root.rglob('*'):
  if p.is_symlink():
   resolved=p.resolve()
   if B not in resolved.parents:raise ValueError('input symlink escapes tooling '+str(p)+' -> '+str(resolved))
for root in [h,B.parents[1]/'dependencies/sysroot/usr/lib/x86_64-linux-gnu']:
 if any(root.glob('libc.so*'))or any(root.glob('ld-linux*')):raise ValueError('host library path exposes replaced libc')
