#include <array>
#include <cstdint>
#include <cstddef>
#include <limits>
#define private public
#include "native_binding.h"
#undef private
#include <cassert>
#include <cstdlib>
#include <vector>
#include <cstdio>
using namespace srw3;
static void setup(native_binding::Binding& b) {
 b.epoch_=2;b.root_=1;b.started_=true;b.failure_armed_=true;
 b.token_.timeline={2,1};b.token_.serial=2;b.token_.depth=1;b.token_.profile=ps1_input::Profile::player52;
 b.input_.timeline_={2,1};b.input_.token_=b.token_;b.input_.locked_=true;b.input_.phase_=ps1_input::Phase::confirmed;
 b.call_.opcode=0xb9;b.call_.sub=2;b.call_.operand=0x80190001;b.call_.target=0x800cacdc;b.call_.depth=3;b.call_.stack[1]=0x80011e6e;b.call_.stack[2]=0x8001702e;
}
int main(){
 native_binding::Binding b,without;setup(b);setup(without);
 std::vector<unsigned char> ram(0x200000);std::array<std::uint32_t,32> g{};
 native_binding::Frame f{};f.memory={ram.data(),ram.size()};f.g=g.data();f.epoch=2;
 const auto saved=ram;
 unsetenv("PSX_SRW_NATIVE_SKIP_AUDIT");b.diagnose_shared_rejection(f,"b9_capture");assert(b.diagnosed_shared_token_[2]==0);
 setenv("PSX_SRW_NATIVE_SKIP_AUDIT","1",1);
 b.diagnose_shared_rejection(f,"b9_capture");b.diagnose_shared_rejection(f,"shared_dispatch");assert(b.diagnosed_shared_token_[2]==2);assert(b.input_.locked_&&b.started_);
 b.fail(native_binding::sequence_reject,native_binding::Failure::shared_scope_dispatch);
 without.fail(native_binding::sequence_reject,native_binding::Failure::shared_scope_dispatch);
 assert(b.input_status().locked&&b.input_status().phase==ps1_input::Phase::closed);
 assert(!b.started_&&!b.pending_&&!b.exit_watch_&&b.token_.serial==0);
 assert(b.counters()==without.counters()&&b.token_failure()==without.token_failure());
 assert(b.input_status().phase==without.input_status().phase&&b.input_status().locked==without.input_status().locked);
 assert(ram==saved);for(auto v:g)assert(v==0);
 setup(b);b.token_.serial=3;b.shared_=native_binding::Binding::Shared::select;b.call_.depth=2;b.call_.stack[1]=0x80011e6e;f.proof.live=native_binding::LiveScript::pinned;b.diagnose_shared_rejection(f,"shared_dispatch");assert(b.diagnosed_shared_token_[2]==3);
 std::puts("PASS audit-off, once-per-token, new-token, unchanged guest state and failure lock");
}
