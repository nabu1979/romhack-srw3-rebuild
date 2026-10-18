#!/usr/bin/env python3
"""Exact declared old-to-neutral card copy, no source modification."""
from pathlib import Path
here=Path(__file__).resolve().parent;old=here.parent/'sfc-card-owner-bridge'
for name in ('card_owner_bridge.hpp','card_owner_bridge.cpp','card_native_bridge.cpp','test_card_bridge.cpp','test_native_bridge.cpp'):
 text=(old/name).read_text()
 text=text.replace('../sfc-profile-session/profile_session.hpp','../sfc-profile-session-v2/profile_session.hpp').replace('../sfc-profile-rifle-adapter/runtime_bridge.hpp','../sfc-profile-neutral-runtime/runtime_bridge.hpp').replace('SRW_SFC_RIFLE_OUTCOME_AUDIT','SRW_SFC_PROFILE_OUTCOME_AUDIT')
 if name=='card_native_bridge.cpp':
  text=text.replace('#include <atomic>\n','').replace('std::atomic_flag card_busy=ATOMIC_FLAG_INIT;\n','')
  text=text.replace('struct CardScope {CardScope(){if(card_busy.test_and_set())card_stop("reentrant card callback");}~CardScope(){card_busy.clear();}};','using CardScope=srw3::profile_neutral::CallbackScope;')
 if (here/name).read_text()!=text:raise SystemExit('Undeclared migration: '+name)
print('PASS five exact neutral card copies; v2 include/shared callback exclusion/audit name only')
