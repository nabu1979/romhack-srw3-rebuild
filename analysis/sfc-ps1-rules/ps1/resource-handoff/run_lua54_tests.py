#!/usr/bin/env python3
"""Run the exact Lua contract tests with the installed Lua library; no packages."""
import ctypes
import ctypes.util
import os
from pathlib import Path
p=Path(__file__).resolve().parent
os.environ['PS1_RESOURCE_DRAFT']=str(p)
lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'))
lib.luaL_newstate.restype=ctypes.c_void_p
lib.luaL_openlibs.argtypes=[ctypes.c_void_p]
lib.luaL_loadfilex.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p]
lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p]
lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)]
lib.lua_tolstring.restype=ctypes.c_char_p
lib.lua_close.argtypes=[ctypes.c_void_p]
L=lib.luaL_newstate()
try:
 lib.luaL_openlibs(L)
 for file in ('resource_contract.lua','observe_resources.lua','test_resource_contract.lua'):
  rc=lib.luaL_loadfilex(L,str(p/file).encode(),None)
  if rc: raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
 rc=lib.lua_pcallk(L,0,1,0,0,None)
 if rc: raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
 rc=lib.luaL_loadfilex(L,str(p/'test_observer_adapter.lua').encode(),None)
 if rc: raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
 rc=lib.lua_pcallk(L,0,1,0,0,None)
 if rc: raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
finally:lib.lua_close(L)
