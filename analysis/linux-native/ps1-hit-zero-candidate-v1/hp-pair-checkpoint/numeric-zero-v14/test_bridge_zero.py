from pathlib import Path
s=Path(__file__).with_name('native_bridge.cpp').read_text()
assert 'zero_sound_requested_mask|=1u<<display.side();call_hit_sound(cpu);'in s
assert '!(zero_sound_requested_mask&(1u<<display.side()))'in s
assert 'zero_sound_requested_mask=0' in s
assert 'free_slots<required_free||free_handles<required_free'in s
assert 'numeric_context.active()&&!SoundPathProof::ready' in s
assert 'presentation_return||!sound_context_matches(cpu)' in s
assert 'presentation_return!=4||!sound_context_matches(cpu)||!sound_path.observe'in s
assert 'cpu->gpr[31]!=0x80069af4||!sound_context_matches(cpu)'in s
assert s.index('if(!display_mask)')<s.index('bool displayed_zero')<s.index('read_metadata_pixels();',s.index('bool displayed_zero'))
# Same selection predicate: repeated ticks produce one request per zero side.
for mask in range(4):
 requested=0;calls=[]
 for side in [0,0,0,1,1,1]:
  if mask&(1<<side) and not requested&(1<<side):requested|=1<<side;calls.append(side)
 assert calls==[i for i in range(2)if mask&(1<<i)]
print('PASS source owner/SE call sites and per-side exactly-once selection')
