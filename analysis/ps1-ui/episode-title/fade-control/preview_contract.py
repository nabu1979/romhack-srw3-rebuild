# SPDX-License-Identifier: MIT
"""Private-output guards for a six-byte English-sprite RAM preview."""
import hashlib, importlib.util, os, struct, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIVATE=HERE.parent/'private'
BASE=ROOT/'episode-title/native-map-overlay/private/build-01'
def need(v,s):
 if not v: raise ValueError(s)
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def fresh(p):
 p=Path(os.path.abspath(p));need(p.resolve()==p and PRIVATE in p.parents and not os.path.lexists(p),'Fresh private unaliased output');return p
def load(p,n,h=None):
 if h:need(digest(p)==h,'Source identity '+n)
 sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m);return m
def at(b,a,n):return b[a-0x8000f800:a-0x8000f800+n]
def word(b,a):return struct.unpack('<I',at(b,a,4))[0]
