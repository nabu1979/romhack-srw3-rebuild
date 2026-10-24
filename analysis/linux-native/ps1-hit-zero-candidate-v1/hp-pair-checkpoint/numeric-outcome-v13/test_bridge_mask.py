from pathlib import Path
s=Path(__file__).with_name('native_bridge.cpp').read_text()
a=s.index('extern "C" int srw_map_before_dispatch');b=s.index('// 0 normal receipt',a);t=s[a:b]
assert t.index('binding.presentation_ready')<t.index('presentation_sides')<t.index('if(!display_mask)')<t.index('read_metadata_pixels()')<t.index('metadata.begin')
u=t[t.index('if(!display_mask)'):t.index('bool displayed_zero')]
assert 'completed_serial=serial' in u and 'completed_epoch=epoch'in u and 'return 0'in u
assert not any(x in u for x in ['metadata.begin','display.start','call_hit_sound','wait_frame'])
assert 'display.start(memory_get_ram_ptr(),memory_get_ram_bytes(),epoch,s,side_count,display_mask)'in t
assert 'const bool override_animation=testing&&presentation_profile_supported(f);'in s
print('PASS miss-only authenticated entry precedes all overlay/SE/lease writes; original commit remains')
