#!/usr/bin/env python3
import ctypes,ctypes.util,os
from pathlib import Path
HERE=Path(__file__).resolve().parent;os.environ['FIXTURE_SOURCE']=str(HERE)
lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'));lib.luaL_newstate.restype=ctypes.c_void_p
lib.luaL_openlibs.argtypes=[ctypes.c_void_p];lib.luaL_loadfilex.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p];lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p];lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p;lib.lua_close.argtypes=[ctypes.c_void_p]
L=lib.luaL_newstate()
try:
 lib.luaL_openlibs(L);rc=lib.luaL_loadfilex(L,str(HERE/'test_fifo_gate.lua').encode(),None)
 if not rc:rc=lib.lua_pcallk(L,0,1,0,0,None)
 if rc:raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
finally:lib.lua_close(L)
