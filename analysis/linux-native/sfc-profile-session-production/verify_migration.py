#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Verify the explicit copy's exact delta; never edit frozen inputs."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def verify():
 pins=json.loads((HERE/'source-pins.json').read_text())['files']
 for name,want in pins.items():
  if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=want:raise ValueError('frozen input changed: '+name)
 old=ROOT/'public/sfc-profile-session-v2'
 h=(old/'profile_session.hpp').read_text();c=(old/'profile_session.cpp').read_text()
 h=h.replace('namespace srw3::profile_session {','namespace srw3::profile_boot_posix { class Runtime; }\nnamespace srw3::profile_session_production {',1).replace('enum class TestBootstrap { explicit_ring_once_v1 };\n','').replace('    // Explicit test bootstrap only. Does not implement the POSIX next-boot\n    // reservation policy. Caller authenticates the declared test ring input.\n    Error initialize_test_once(TestBootstrap,const RngState&) noexcept;\n','')
 h=h.replace('class Lifetime {\n','class Lifetime {\n    // Only the fixed durable reservation owner may publish the initial ring.\n    friend class srw3::profile_boot_posix::Runtime;\n',1)
 c=c.replace('namespace srw3::profile_session {','namespace srw3::profile_session_production {',1)
 start=c.index('Error Lifetime::initialize_test_once(');end=c.index('bool Lifetime::battle_matches(',start);c=c[:start]+c[end:]
 banner='// Private prototype; no new license grant. Explicit production-boot copy.\n'
 for name,expected in [('profile_session.hpp',h),('profile_session.cpp',c)]:
  if (HERE/name).read_text()!=banner+expected:raise ValueError('nonallowlisted production copy delta: '+name)
 return {'frozen_source_pins':len(pins),'exact_migration_files':2,'transition_bodies_unchanged':True}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
