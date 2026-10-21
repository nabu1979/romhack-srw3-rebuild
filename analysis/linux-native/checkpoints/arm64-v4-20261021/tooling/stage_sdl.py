"""Stage only the privately compiled SDL, retaining original package receipts."""
from pathlib import Path
import hashlib,json,shutil,os,subprocess
B=Path(__file__).resolve().parent;src=B/'sdl-install';dst=B/'target'
lib=src/'usr/lib/aarch64-linux-gnu/libSDL2-2.0.so.0.3200.4'
assert lib.is_file();assert 'AArch64' in subprocess.check_output(['readelf','-h',str(lib)],text=True);files={}
for p in src.rglob('*'):
 if p.is_symlink():
  assert src in p.resolve().parents
  q=dst/p.relative_to(src)
  if q.is_symlink():q.unlink()
 elif p.is_file():files[str(p.relative_to(src))]=hashlib.sha256(p.read_bytes()).hexdigest()
shutil.copytree(src,dst,symlinks=True,dirs_exist_ok=True)
assert all(hashlib.sha256((dst/n).read_bytes()).hexdigest()==h for n,h in files.items())
for p in src.rglob('*'):
 if p.is_symlink():assert dst in (dst/p.relative_to(src)).resolve().parents
pc=(dst/'usr/lib/aarch64-linux-gnu/pkgconfig/sdl2.pc').read_text();assert 'Version: 2.32.4'in pc
(B/'SDL_STAGE.json').write_text(json.dumps({'version':'2.32.4','files':files,'private_target_only':True},indent=2)+'\n')
print('SDL_STAGED',len(files))
