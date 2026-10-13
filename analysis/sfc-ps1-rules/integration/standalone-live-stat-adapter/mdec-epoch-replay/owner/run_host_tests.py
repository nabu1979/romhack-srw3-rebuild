#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Preinstalled Lua5.4 shared-library host fixture runner; no emulator launch."""
import argparse,ctypes,ctypes.util,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--legacy',action='store_true');args=p.parse_args()
os.environ['PHASE76_ROOT']=str(HERE)
lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'));lib.luaL_newstate.restype=ctypes.c_void_p
lib.luaL_openlibs.argtypes=[ctypes.c_void_p];lib.luaL_loadfilex.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p]
lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p]
lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p;lib.lua_close.argtypes=[ctypes.c_void_p]
L=lib.luaL_newstate()
if not L:raise RuntimeError('Lua state allocation failed')
try:
 lib.luaL_openlibs(L);name='test_owner_observer_phase76.lua' if args.legacy else 'test_owner_observer.lua'
 rc=lib.luaL_loadfilex(L,str(HERE/name).encode(),None)
 if not rc:rc=lib.lua_pcallk(L,0,1,0,0,None)
 if rc:raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
finally:lib.lua_close(L)
