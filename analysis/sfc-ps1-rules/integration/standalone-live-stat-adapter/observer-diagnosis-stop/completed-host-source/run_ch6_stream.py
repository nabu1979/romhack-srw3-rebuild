#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded preinstalled Lua5.4 host mock, no emulator or game process."""
import argparse,ctypes,ctypes.util,json,os,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['normal','io_failure','bad_mode','reentry'],default='normal');p.add_argument('--calls',type=int,default=30000);a=p.parse_args()
if not 11212<=a.calls<=50000:raise ValueError('Fixed finite call range11212..50000')
os.environ['PHASE76_SOURCE']=str(HERE.parent/'phase82-semantic-replay');os.environ['PHASE83_MODE']=a.mode
lib=ctypes.CDLL(ctypes.util.find_library('lua5.4'));P=ctypes.c_void_p;I=ctypes.c_int
lib.luaL_newstate.restype=P;lib.luaL_openlibs.argtypes=[P];lib.luaL_loadfilex.argtypes=[P,ctypes.c_char_p,ctypes.c_char_p];lib.lua_pcallk.argtypes=[P,I,I,I,ctypes.c_longlong,P];lib.lua_tolstring.argtypes=[P,I,ctypes.POINTER(ctypes.c_size_t)];lib.lua_tolstring.restype=ctypes.c_char_p;lib.lua_gettop.argtypes=[P];lib.lua_gettop.restype=I;lib.lua_getglobal.argtypes=[P,ctypes.c_char_p];lib.lua_pushinteger.argtypes=[P,ctypes.c_longlong];lib.lua_settop.argtypes=[P,I];lib.lua_close.argtypes=[P]
L=lib.luaL_newstate();start=time.monotonic();tops=[];first_error=None
try:
 lib.luaL_openlibs(L);rc=lib.luaL_loadfilex(L,str(HERE/'test_ch6_stream.lua').encode(),None)
 if not rc:rc=lib.lua_pcallk(L,0,0,0,0,None)
 if rc:raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
 top=lib.lua_gettop(L)
 for i in range(1,a.calls+1):
  lib.lua_getglobal(L,b'phase83_step');lib.lua_pushinteger(L,i);rc=lib.lua_pcallk(L,1,0,0,0,None)
  if rc:
   first_error={'call':i,'error':lib.lua_tolstring(L,-1,None).decode()};lib.lua_settop(L,top);break
  if lib.lua_gettop(L)!=top:raise RuntimeError('Lua C stack grew between host callback calls')
  if i%1000==0:tops.append({'call':i,'top':lib.lua_gettop(L)})
 lib.lua_getglobal(L,b'phase83_finish');rc=lib.lua_pcallk(L,0,1,0,0,None)
 if rc:raise RuntimeError(lib.lua_tolstring(L,-1,None).decode())
 result=json.loads(lib.lua_tolstring(L,-1,None).decode());result.update(first_host_error=first_error,c_stack_samples=tops,c_stack_stable=True,wall_seconds=time.monotonic()-start)
 if a.mode in ['normal','reentry'] and first_error is not None:raise RuntimeError('Unexpected host exception: '+str(first_error))
 if a.mode in ['io_failure','bad_mode']:
  expected='phase83_injected_write_failure' if a.mode=='io_failure' else 'otc_mode:'
  traces=result['traces'];first_trace=traces.get('1','') if isinstance(traces,dict) else traces[0]
  if not first_error or first_error['call']!=11212 or expected not in first_trace:raise RuntimeError('Expected negative control did not match')
 if result['io_depth_min']!=result['io_depth_max']:raise RuntimeError('Sampled stack depth grew')
 print(json.dumps(result,indent=2,sort_keys=True))
finally:lib.lua_close(L)
