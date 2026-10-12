#!/usr/bin/env python3
"""Test bundled SDL disk backend using an explicit generated tone, never game audio."""
import ctypes as C, os, sys, math, array, json, time
from pathlib import Path
out=Path(sys.argv[1]).resolve(); out.mkdir(parents=True,exist_ok=False)
lib=Path(sys.argv[2]).resolve()
os.environ['SDL_AUDIO_DRIVER']='disk'
os.environ['SDL_AUDIO_DISK_OUTPUT_FILE']=str(out/'fixture-only.f32le')
os.environ['SDL_AUDIO_DEVICE_SAMPLE_FRAMES']='441'
s=C.CDLL(str(lib))
class Spec(C.Structure):_fields_=[('format',C.c_uint32),('channels',C.c_int),('freq',C.c_int)]
def fn(n,rest,args):f=getattr(s,n); f.restype=rest;f.argtypes=args; return f
hint=fn('SDL_SetHint',C.c_bool,[C.c_char_p,C.c_char_p]);err=fn('SDL_GetError',C.c_char_p,[])
init=fn('SDL_InitSubSystem',C.c_bool,[C.c_uint32]);driver=fn('SDL_GetCurrentAudioDriver',C.c_char_p,[])
open_=fn('SDL_OpenAudioDevice',C.c_uint32,[C.c_uint32,C.POINTER(Spec)]);format_=fn('SDL_GetAudioDeviceFormat',C.c_bool,[C.c_uint32,C.POINTER(Spec),C.POINTER(C.c_int)])
pause=fn('SDL_PauseAudioDevice',C.c_bool,[C.c_uint32]);resume=fn('SDL_ResumeAudioDevice',C.c_bool,[C.c_uint32]);stream_=fn('SDL_CreateAudioStream',C.c_void_p,[C.POINTER(Spec),C.POINTER(Spec)])
put=fn('SDL_PutAudioStreamData',C.c_bool,[C.c_void_p,C.c_void_p,C.c_int]);bind=fn('SDL_BindAudioStream',C.c_bool,[C.c_uint32,C.c_void_p]);flush=fn('SDL_FlushAudioStream',C.c_bool,[C.c_void_p]);destroy=fn('SDL_DestroyAudioStream',None,[C.c_void_p]);close=fn('SDL_CloseAudioDevice',None,[C.c_uint32]);quit_=fn('SDL_QuitSubSystem',None,[C.c_uint32])
# Test Redux's normal-priority fallback hint cannot override environment priority.
r={'set_dummy_hint_return':hint(b'SDL_AUDIO_DRIVER',b'dummy'),'set_64_hint_return':hint(b'SDL_AUDIO_DEVICE_SAMPLE_FRAMES',b'64')}
assert init(0x10),err();r['driver']=driver().decode();assert r['driver']=='disk'
spec=Spec(0x8120,2,44100);dev=open_(0xffffffff,C.byref(spec));assert dev,err();pause(dev)
got=Spec();frames=C.c_int();assert format_(dev,C.byref(got),C.byref(frames));r['format']={'format_enum':got.format,'channels':got.channels,'sample_rate':got.freq,'period_frames':frames.value}
st=stream_(C.byref(spec),C.byref(spec));assert st,err()
a=array.array('f',[.2*math.sin(2*math.pi*440*n/44100) for n in range(44100) for _ in range(2)])
b=C.create_string_buffer(a.tobytes());assert put(st,b,len(a)*4),err();flush(st);assert bind(dev,st),err();start=time.monotonic();resume(dev);snapshots=[]
fflush=C.CDLL(None).fflush;fflush.argtypes=[C.c_void_p];fflush.restype=C.c_int
while time.monotonic()-start < 1.2:
 before=(out/'fixture-only.f32le').stat().st_size
 assert fflush(None)==0
 after=(out/'fixture-only.f32le').stat().st_size
 snapshots.append({'elapsed':time.monotonic()-start,'before':before,'after':after,'flushed_pending':after-before})
 time.sleep(.001)
r['timing_observation']={'observations':len(snapshots),'max_stdio_pending_bytes':max(x['flushed_pending']for x in snapshots),'all_flushed_sizes_whole_period':all(x['after']%(441*8)==0 for x in snapshots),'unique_nonzero_flushed_increments':sorted(set(b['after']-a['after'] for a,b in zip(snapshots,snapshots[1:]) if b['after']!=a['after']))}
(out/'offset-observations.json').write_text(json.dumps(snapshots))
pause(dev);r['wall_seconds']=time.monotonic()-start;destroy(st);close(dev);quit_(0x10)
raw=(out/'fixture-only.f32le').read_bytes(); aa=array.array('f');aa.frombytes(raw);r.update(bytes=len(raw),sample_frames=len(aa)//2,seconds=len(aa)/2/44100,peak=max(map(abs,aa)),nonzero_samples=sum(x!=0 for x in aa))
assert r['peak']>.19 and r['nonzero_samples']>80000
(out/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
