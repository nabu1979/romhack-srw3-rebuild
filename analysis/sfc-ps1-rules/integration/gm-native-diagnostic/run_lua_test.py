#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import argparse,ctypes,ctypes.util,os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('file',type=Path);p.add_argument('--root',type=Path);a=p.parse_args()
source=Path(__file__).resolve().parent;os.environ['PHASE66_SOURCE']=str(source);os.environ.setdefault('PS1_NATIVE_DRAFT',str(source))
if a.root:
 a.root.mkdir(exist_ok=False);os.environ['PHASE66_TEST_ROOT']=str(a.root.resolve())
 for n in('positive','wrong_value','wrong_address','helper_en','duplicate'):(a.root/n).mkdir()
lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'));lib.luaL_newstate.restype=ctypes.c_void_p
lib.luaL_openlibs.argtypes=[ctypes.c_void_p];lib.luaL_loadfilex.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p]
lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p]
lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p;lib.lua_close.argtypes=[ctypes.c_void_p]
L=lib.luaL_newstate()
try:
 lib.luaL_openlibs(L);rc=lib.luaL_loadfilex(L,str(a.file.resolve()).encode(),None)
 if rc:raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
 rc=lib.lua_pcallk(L,0,1,0,0,None)
 if rc:raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
finally:lib.lua_close(L)
