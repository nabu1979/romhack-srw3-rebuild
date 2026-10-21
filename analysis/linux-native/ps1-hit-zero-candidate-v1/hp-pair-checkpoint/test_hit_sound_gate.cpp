#include "hit_sound_gate.h"
#include <vector>
#include <cstdio>
#include <cstdlib>
using srw3::map_presentation::HitSoundGate;
static void ck(bool v){if(!v)std::abort();}
int main(){
 std::vector<unsigned char> r(0x200000);auto put=[&](unsigned a,unsigned v,unsigned n){for(unsigned i=0;i<n;++i)r[a+i]=v>>(8*i);};
 put(0x156a10,57,1);put(0x15664c,0x801ac4e8,4);put(0x156a1c,0xffff,2);const auto original=r;
 ck(HitSoundGate::ready(r.data(),r.size()));
 for(unsigned a:{0x156a14u,0x156a10u,0x15664cu,0x156a2cu,0x156a1cu}){r[a]^=1;auto b=r;HitSoundGate g;ck(!g.begin(r.data(),r.size())&&r==b);r[a]^=1;}
 HitSoundGate g;ck(g.begin(r.data(),r.size())&&g.requested()&&r==original);ck(!g.begin(r.data(),r.size()));put(0x156a1c,15,2);ck(g.complete(r.data(),r.size(),1));put(0x156a1c,0xffff,2);ck(!g.begin(r.data(),r.size()));
 for(unsigned result:{0u,0xffffffffu}){HitSoundGate bad;ck(bad.begin(r.data(),r.size()));ck(!bad.complete(r.data(),r.size(),result));ck(!bad.begin(r.data(),r.size()));}
 std::puts("PASS sound request gate: pinned free slot0 only, one-shot, no state writes or stealing");
}
