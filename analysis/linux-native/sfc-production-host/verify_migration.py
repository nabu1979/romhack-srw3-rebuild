#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def verify():
 pins=json.loads((HERE/'source-pins.json').read_text())['files']
 for path,digest in pins.items():
  if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:raise ValueError('frozen source changed: '+path)
 old=ROOT/'public/sfc-profile-card-neutral'
 for name in ('card_owner_bridge.hpp','card_owner_bridge.cpp'):
  expected=(old/name).read_text().replace('../sfc-profile-session-v2/profile_session.hpp','../sfc-profile-session-production/profile_session.hpp').replace('namespace srw3::card_bridge','namespace srw3::production_card_bridge').replace('namespace life=profile_session;','namespace life=profile_session_production;')
  if name.endswith('.cpp'):expected='// Private prototype additions; no new license grant. Explicit namespace copy.\n'+expected
  if (HERE/name).read_text()!=expected:raise ValueError('nonallowlisted card-core delta')
 test=(old/'test_card_bridge.cpp').read_text();start=test.index('struct Fixture {');end=test.index('template<class F>void reject',start)
 expected='#pragma once\n// Private prototype; no new license grant. Exact existing authored test helper.\n// Extracted from the pinned neutral card test, with no game/save payload.\n'+test[start:end]
 if (HERE/'synthetic_vm_fixture.hpp').read_text()!=expected:raise ValueError('test fixture altered')
 return {'pinned_sources':len(pins),'card_transition_bodies_unchanged':True,'synthetic_helper_exact_extract':True}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
