from pathlib import Path
s=(Path(__file__).parent/'native_bridge.cpp').read_text()
a=s[s.index('extern "C" void srw_map_sound_block'):s.index('extern "C" int srw_map_before_dispatch')]
assert a.index('if(!sound_path.active())return;')<a.index('presentation_return!=4')<a.index('sound_path.observe')
assert 'pair_context.matches' in a and 'presentation_fatal' in a
call=s[s.index('void call_hit_sound'):s.index('void call_palette')]
assert call.index('HitSoundGate::ready')<call.index('hit_sound.begin')<call.index('sound_path.begin')<call.index('cpu->pc=0x80056db8')
assert call.count('cpu->pc=0x80056db8')==1
ret=s[s.index(' if(presentation_return==4)'):s.index(' if(presentation_return==2)')]
assert ret.index('pair_context.matches')<ret.index('sound_path.complete')<ret.index('std::copy(presentation_regs')
assert 'audible_unverified=1' in ret
print('PASS sound bridge: inactive no-op, active identity failclosed, old free0 first, one original call, proof before restore')
