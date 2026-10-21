"""Local-only: extract RAM from an existing private checkpoint; never upload it."""
from pathlib import Path
import argparse,importlib.util
p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--compare-module',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
s=importlib.util.spec_from_file_location('comparison',a.compare_module);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
r=m.ram(a.checkpoint)
if len(r)!=0x200000:raise ValueError('not PS1 RAM size')
if a.output.exists():raise FileExistsError(a.output)
a.output.write_bytes(r)
