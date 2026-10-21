"""Static integration-order regression; does not execute or mutate guest code."""
from pathlib import Path
s=(Path(__file__).parent/'native_bridge.cpp').read_text()
f=s[s.index('bool presentation_sides('):s.index('bool presentation_profile_supported(){')]
entry=f.index('else if(pair_context.active()&&!pair_context.matches(')
assert entry<f.index('auto a=admit_profile(profile);')
assert entry<f.index('if(candidate.profile!=Profile::unsupported')
assert 'calculation]))return false;' in f[entry:f.index('if(!p',entry)]
b=s[s.index('extern "C" int srw_map_before_dispatch'):]
assert b.index('if(!presentation_sides(')<b.index('if(!metadata.begin(')<b.index('action=display.start(')
assert b.index('pair_source_identity_changed')<b.index('if(metadata_restoring)')
print('PASS bridge order: active context entry gate precedes old classifier and all metadata/display writes; active restore gate precedes final restoration')
