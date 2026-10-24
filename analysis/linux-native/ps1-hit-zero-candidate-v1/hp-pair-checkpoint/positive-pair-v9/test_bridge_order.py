"""Static ordering regression; does not execute or alter guest state."""
from pathlib import Path
p=Path(__file__).with_name('native_bridge.cpp');s=p.read_text();f=s[s.index('bool presentation_sides('):s.index('bool presentation_profile_supported()',s.index('bool presentation_sides('))]
assert f.index('if(branch_probe){pair_context.reset();lethal_defense_context.reset();positive_pair_context.reset();}')<f.index('auto a=admit_profile(profile)')
assert f.index('if(!branch_probe&&lethal_defense_context.active()&&')<f.index('auto a=admit_profile(profile)')
assert f.index('else if(pair_context.active()&&!pair_context.matches')<f.index('auto a=admit_profile(profile)')
t=s[s.index('extern "C" int srw_map_before_dispatch'):]
assert t.index('lethal_defense_context.active()&&(display.active()||metadata_restoring)')<t.index('if(metadata_restoring)')<t.index('read_metadata_pixels()')
assert 'completed_epoch=epoch;pair_context.reset();lethal_defense_context.reset();positive_pair_context.reset();' in t
print('PASS bridge entry/tick/restore ordering: both active source contexts guard old classifier and metadata writes')

assert f.index("matches_withdrawal(binding.completed_withdrawal") < f.index("auto a=admit_profile(profile)")
assert t.index("matches_withdrawal(binding.completed_withdrawal") < t.index("if(metadata_restoring)")

assert f.index("if(!branch_probe&&positive_pair_context.active()") < f.index("auto a=admit_profile(profile)")
assert t.index("positive_pair_context.active()&&(display.active()||metadata_restoring)") < t.index("if(metadata_restoring)")
