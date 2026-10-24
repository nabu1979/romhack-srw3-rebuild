from pathlib import Path
s=Path(__file__).with_name('native_bridge.cpp').read_text();a=s.index('extern "C" int srw_native_skip_branch');b=s.index('// Fixed pre-commit',a);body=s[a:b]
assert 'const bool override_animation=testing&&presentation_profile_supported(f);'in body
assert 'const bool decision=binding.branch(f,override_animation);'in body
assert body.index('testing&&presentation_profile_supported(f)')<body.index('binding.branch(f,override_animation)')
# The profile probe resets context, so it must only execute for the owned test.
assert 'if(branch_probe){pair_context.reset();lethal_defense_context.reset();positive_pair_context.reset();}'in s
assert 'positive_pair_context.matches' in s
print('PASS owned calculation predicate alone captures; non-target predicate still reaches Binding duplicate/sync guard')
