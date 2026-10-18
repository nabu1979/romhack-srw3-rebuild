#!/usr/bin/env python3
"""Read-only exact v2 migration check. Does not generate/overwrite components."""
from pathlib import Path
root=Path(__file__).resolve().parent
old=root.parent/'sfc-profile-rifle-adapter'
for name in ('rifle_session_adapter.hpp','rifle_session_adapter.cpp','contract_pins.hpp'):
    expected=(old/name).read_text()
    if name=='rifle_session_adapter.hpp':
        assert expected.count('../sfc-profile-session/profile_session.hpp')==1
        expected=expected.replace('../sfc-profile-session/profile_session.hpp','../sfc-profile-session-v2/profile_session.hpp')
    if (root/name).read_text()!=expected:raise SystemExit('Migration differs: '+name)
print('PASS rifle adapter/cpp/binding exact migration; sole include change to v2')
