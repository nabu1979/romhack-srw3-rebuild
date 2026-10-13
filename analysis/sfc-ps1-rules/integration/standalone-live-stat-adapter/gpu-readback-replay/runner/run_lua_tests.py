#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import argparse,ctypes,ctypes.util,json,os,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def run(path):
 os.environ['PHASE76_SOURCE']=str(HERE);os.environ['PHASE76_ORIGINAL']=str(ROOT/'repo-candidate/analysis/sfc-ps1-rules/integration/gm-native-diagnostic')
 lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'));lib.luaL_newstate.restype=ctypes.c_void_p
 lib.luaL_openlibs.argtypes=[ctypes.c_void_p];lib.luaL_loadfilex.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p]
 lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p]
 lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p;lib.lua_close.argtypes=[ctypes.c_void_p]
 L=lib.luaL_newstate()
 try:
  lib.luaL_openlibs(L);rc=lib.luaL_loadfilex(L,str(path).encode(),None)
  if not rc:rc=lib.lua_pcallk(L,0,1,0,0,None)
  if rc:raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
 finally:lib.lua_close(L)
def main():
 p=argparse.ArgumentParser();p.add_argument('files',nargs='*');a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='lua-tests-',dir=HERE) as tmp:
  os.environ['PHASE76_TEST_ROOT']=tmp
  for name in ['positive','wrong_value','wrong_address','helper_en','duplicate']:(Path(tmp)/name).mkdir()
  for name in a.files or ['test_native_observer.lua','test_resource_gate.lua','test_continuous_glue.lua']:run(HERE/name)
if __name__=='__main__':main()
