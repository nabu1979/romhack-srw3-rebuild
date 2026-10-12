#!/usr/bin/env python3
"""Create a separately named observational A/V capture from the verified six-byte prototype."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent
S=H.parents[1]/'japanese-only-prototype/public'
names=['preview_contract.py','run_preview.py','observe_entry.lua','observe_native.lua']
hashes={n:hashlib.sha256((S/n).read_bytes()).hexdigest() for n in names}
for n in names:
 p=H/n
 if p.exists():raise RuntimeError('fresh derived source required '+n)
 p.write_bytes((S/n).read_bytes())
p=H/'observe_native.lua';s=p.read_text()
s=s.replace("local function capture(n,full)",'''-- Recording is host-only: flush the SDL disk stream and observe its byte offset.
-- No game RAM, registers, media, or audio are changed by this timestamp path.
ffi.cdef('int fflush(void *stream); int clock_gettime(int clk, void *ts);')
local hostTime=ffi.new('int64_t[2]')
local function audioMark()
 assert(ffi.C.fflush(nil)==0,'Host output flush failed')
 assert(ffi.C.clock_gettime(1,hostTime)==0,'Monotonic timestamp failed')
 local ns=tonumber(hostTime[0])*1000000000+tonumber(hostTime[1])
 local f=assert(io.open(assert(os.getenv('SDL_AUDIO_DISK_OUTPUT_FILE')),'rb'))
 local n=assert(f:seek('end'));f:close();assert(n%8==0,'PCM frame alignment')
 return {bytes=n,sample_frame=n/8,host_monotonic_ns=ns}
end
local function capture(n,full)''')
s=s.replace(" local ss=PCSX.GPU.takeScreenShot();save(n..'.pixels',tostring(ss.data));save(n..'.json',j({frame=frame,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),state=state()})..'\\n')", " local markBefore=audioMark();local ss=PCSX.GPU.takeScreenShot();local markAfter=audioMark();save(n..'.pixels',tostring(ss.data));save(n..'.json',j({frame=frame,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),state=state(),audio_before=markBefore,audio_after=markAfter})..'\\n')")
assert 'local markBefore=audioMark()' in s
s=s.replace(' frame=frame+1\n',' frame=frame+1\n if frame>=9000 and frame%2==0 then capture(string.format(\'continuous-%05d\',frame),false)end\n')
p.write_text(s)
p=H/'run_preview.py';s=p.read_text()
s=s.replace("MALLOC_ARENA_MAX='2'","MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='disk',SDL_AUDIO_DEVICE_SAMPLE_FRAMES='441',SDL_AUDIO_DISK_TIMESCALE='1',SDL_AUDIO_DISK_OUTPUT_FILE=str(work/'game-audio.f32le'))\n # Avoid inheriting audio-related host settings beyond this controlled disk output.\n env.pop('SDL_AUDIODRIVER',None)\n # END A/V ENV\n dummy=dict(MALLOC_ARENA_MAX='2'")
s=s.replace("'video_playback_assumption_hz':60", "'video_playback_assumption_hz':None,'continuous_capture_vsync_stride':2,'continuous_capture_start_vsync':9000,'audio_backend':'SDL disk','audio_format':'f32le','audio_rate':44100,'audio_channels':2,'audio_period_frames':441,'audio_speed_setting_default':1,'audio_nullsync_default':False,'audio_pcm_offset_per_capture':True,'audio_sync_claim':'Observed flushed output sample offset, not sample-exact emulated sound synchronization'")
p.write_text(s)
(H/'derived-source-provenance.json').write_text(json.dumps({'source_directory':S.relative_to(H.parents[2]).as_posix(),'source_directory_basis':'workbench root','source_sha256':hashes,'derived_sha256':{n:hashlib.sha256((H/n).read_bytes()).hexdigest()for n in names},'changes':['New private output root','SDL disk output environmental settings','Every-two-VSync capture from frame 9000 through final loop boundary','Each capture brackets screenshot with flushed PCM file byte offsets and monotonic host timestamps'],'gameplay_logic_unchanged':True},indent=2)+'\n')
print(json.dumps(hashes,indent=2))
