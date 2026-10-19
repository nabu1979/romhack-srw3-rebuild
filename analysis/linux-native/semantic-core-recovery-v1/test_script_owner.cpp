// Authored synthetic host-only tests. No game data or guest execution.
#include "script_owner.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
using namespace srw::semantic_skip;
namespace {
unsigned checks = 0, cases = 0;
#define CHECK(x) do { ++checks; if (!(x)) { std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); std::exit(1); } } while(false)
constexpr InstallProof entry{true,true,true,true,true,true,true,true};
constexpr PhaseProof retirement{true,true,true,true,true,true,true};
constexpr TerminalProof terminal{true,true,true,true,true};
constexpr RearmProof next_battle{true,true,true,true,true};
struct Fixture {
  std::array<std::uint8_t, 280> original0{}, replacement0{};
  std::array<std::uint8_t, 322> original1{}, replacement1{};
  std::array<std::uint8_t, 618> ram{}; // 8 guard bytes on each side.
  Owner owner{1};
  unsigned reads{}, write_calls{}, writes{};
  unsigned fail_read_at{}, corrupt_read_at{}, reenter_read_at{};
  unsigned fail_write_after{603}, corrupt_write_at{}, reenter_write_at{};
  bool write_return_false{}, attempted_reentry{};
  std::size_t corrupt_offset{};
  Fixture() {
    ram.fill(0xCC);
    for (std::size_t i=0; i<original0.size(); ++i) {
      original0[i]=static_cast<std::uint8_t>(i*13+7); replacement0[i]=original0[i]^0xA5;
    }
    for (std::size_t i=0; i<original1.size(); ++i) {
      original1[i]=static_cast<std::uint8_t>(i*13+83); replacement1[i]=original1[i]^0xA5;
    }
    std::copy(original0.begin(),original0.end(),ram.begin()+8);
    std::copy(original1.begin(),original1.end(),ram.begin()+288);
  }
  InstallRequest request(std::uint64_t battle=1) const {
    InstallRequest r;
    r.token={1,battle}; r.addresses=kOwnedAddresses;
    // The exact saved adapter aggregate-assignment idiom, with two different
    // std::array capacities. This is a source API compatibility check.
    r.original={original0,original1}; r.replacement={replacement0,replacement1};
    r.proof=entry; return r;
  }
  Memory memory() { return {this,0x80000000,0x200000,read,write}; }
  static bool read(void* p,const std::array<ReadSpan,2>& spans) noexcept {
    auto& f=*static_cast<Fixture*>(p); ++f.reads;
    if (f.reenter_read_at==f.reads) {
      f.attempted_reentry=true;
      CHECK(f.owner.change_timeline(2).disposition==Disposition::stop_dispatch);
    }
    if (f.fail_read_at==f.reads) return false;
    if (f.corrupt_read_at==f.reads) f.ram[8+f.corrupt_offset]^=1;
    for (std::size_t i=0;i<2;++i) {
      CHECK(spans[i].address==kOwnedAddresses[i]);
      CHECK(spans[i].size==(i==0?280u:322u));
      std::copy_n(f.ram.data()+(i==0?8:288),spans[i].size,spans[i].bytes);
    }
    return true;
  }
  static bool write(void* p,const std::array<WriteSpan,2>& spans) noexcept {
    auto& f=*static_cast<Fixture*>(p); ++f.write_calls;
    CHECK(f.owner.state()==State::installed); // BEFORE even first byte.
    unsigned wrote=0;
    for (std::size_t i=0;i<2;++i) {
      CHECK(spans[i].address==kOwnedAddresses[i]);
      CHECK(spans[i].size==(i==0?280u:322u));
      for (std::size_t j=0;j<spans[i].size;++j) {
        if (wrote==f.fail_write_after) return false;
        f.ram[(i==0?8:288)+j]=spans[i].bytes[j]; ++wrote; ++f.writes;
        if (f.reenter_write_at==wrote) {
          f.attempted_reentry=true;
          CHECK(f.owner.rearm({1,2},next_battle).disposition==Disposition::stop_dispatch);
          return false;
        }
      }
    }
    if (f.corrupt_write_at==f.write_calls) f.ram[8+f.corrupt_offset]^=1;
    return !f.write_return_false;
  }
  void installed() {
    CHECK(owner.install(request(),memory()).outcome==Outcome::installed);
    CHECK(owner.state()==State::installed && writes==602);
  }
  void restored() {
    installed();
    CHECK(owner.phase({1,1},retirement,memory()).outcome==Outcome::restored);
    CHECK(owner.state()==State::completed && writes==1204);
    CHECK(std::equal(original0.begin(),original0.end(),ram.begin()+8));
    CHECK(std::equal(original1.begin(),original1.end(),ram.begin()+288));
    for (std::size_t i=0;i<8;++i) CHECK(ram[i]==0xCC && ram[610+i]==0xCC);
  }
};
void happy_path() {
  Fixture f;
  CHECK(f.owner.timeline()==1 && f.owner.state()==State::empty);
  f.restored(); const auto reads=f.reads;
  CHECK(f.owner.phase({1,1},{},{}).outcome==Outcome::already_restored);
  CHECK(f.reads==reads && f.writes==1204);
  CHECK(f.owner.install(f.request(2),f.memory()).disposition==Disposition::continue_restored);
  CHECK(f.owner.rearm({1,2},next_battle).reason==Reject::not_released);
  CHECK(f.owner.finish_battle({1,1},terminal,f.memory()).outcome==Outcome::terminal);
  CHECK(f.owner.terminal_verified());
  CHECK(f.owner.rearm({1,2},next_battle).outcome==Outcome::rearmed);
  CHECK(f.owner.state()==State::empty && !f.owner.terminal_verified());
  CHECK(f.owner.install(f.request(3),f.memory()).reason==Reject::token);
  CHECK(f.writes==1204);
  CHECK(f.owner.install(f.request(2),f.memory()).outcome==Outcome::installed);
  CHECK(f.owner.phase({1,2},retirement,f.memory()).outcome==Outcome::restored);
  CHECK(f.owner.finish_battle({1,2},terminal,f.memory()).outcome==Outcome::terminal);
  CHECK(f.owner.rearm({1,3},next_battle).outcome==Outcome::rearmed);
  CHECK(f.writes==2408);
  ++cases;
}
void proof_guards() {
  bool InstallProof::* entry_fields[]={&InstallProof::evaluated_visual_lease,&InstallProof::current_entry,
    &InstallProof::source_identity,&InstallProof::permitted_finite_tape,&InstallProof::task_writer_closure,
    &InstallProof::resource_ownership,&InstallProof::serialized_callbacks,&InstallProof::ordinary_store_path};
  for (auto field:entry_fields) {
    Fixture f; auto r=f.request(); r.proof.*field=false; const auto before=f.ram;
    CHECK(f.owner.install(r,f.memory()).disposition==Disposition::continue_original);
    CHECK(f.owner.state()==State::empty && f.ram==before && f.writes==0 && f.reads==0); ++cases;
  }
  bool PhaseProof::* phase_fields[]={&PhaseProof::exact_retirement_seam,&PhaseProof::original_vm_prefix,
    &PhaseProof::no_live_vm_references,&PhaseProof::no_live_or_pending_tasks,&PhaseProof::quiet_producers,
    &PhaseProof::ordinary_store_path,&PhaseProof::retained_control_flow};
  for (auto field:phase_fields) {
    Fixture f; f.installed(); auto p=retirement; p.*field=false;
    CHECK(f.owner.phase({1,1},p,f.memory()).disposition==Disposition::stop_dispatch);
    CHECK(f.writes==602 && f.owner.state()==State::failed); ++cases;
  }
  bool TerminalProof::* terminal_fields[]={&TerminalProof::original_cleanup_finished,
    &TerminalProof::original_result_commit_finished,&TerminalProof::output_release_boundary_verified,
    &TerminalProof::no_new_producers,&TerminalProof::serialized_owner};
  for (auto field:terminal_fields) {
    Fixture f; f.restored(); auto p=terminal; p.*field=false;
    CHECK(f.owner.finish_battle({1,1},p,f.memory()).disposition==Disposition::stop_dispatch);
    CHECK(!f.owner.terminal_verified() && f.writes==1204); ++cases;
  }
  bool RearmProof::* rearm_fields[]={&RearmProof::previous_output_lease_ended,&RearmProof::new_prompt_qualified,
    &RearmProof::fresh_square_request,&RearmProof::original_result_owner,&RearmProof::serialized_owner};
  for (auto field:rearm_fields) {
    Fixture f; f.restored(); CHECK(f.owner.finish_battle({1,1},terminal,f.memory()).outcome==Outcome::terminal);
    auto p=next_battle; p.*field=false;
    CHECK(f.owner.rearm({1,2},p).reason==Reject::proof);
    CHECK(f.owner.state()==State::completed && f.writes==1204); ++cases;
  }
}
void identity_and_shape() {
  for (unsigned i=0;i<602;++i) {
    Fixture f; f.ram[8+i]^=1; const auto before=f.ram;
    CHECK(f.owner.install(f.request(),f.memory()).reason==Reject::original_bytes);
    CHECK(f.owner.state()==State::empty && f.writes==0 && f.ram==before); ++cases;
  }
  for (unsigned i=0;i<602;++i) {
    Fixture f; f.installed(); f.ram[8+i]^=1; const auto before=f.ram;
    CHECK(f.owner.phase({1,1},retirement,f.memory()).reason==Reject::owned_bytes);
    CHECK(f.owner.state()==State::failed && f.writes==602 && f.ram==before); ++cases;
  }
  for (unsigned i=0;i<12;++i) {
    Fixture f; auto r=f.request(); auto m=f.memory();
    switch(i) {
      case 0:r.token.battle=0;break; case 1:r.token.timeline=2;break;
      case 2:r.addresses[0]++;break; case 3:r.addresses[1]=r.addresses[0];break;
      case 4:r.original[0].size--;break; case 5:r.replacement[1].size++;break;
      case 6:r.original[1].bytes=nullptr;break; case 7:r.replacement[0].bytes=nullptr;break;
      case 8:m.base=0;break; case 9:m.size=0x1fffff;break;
      case 10:m.read=nullptr;break; case 11:m.write=nullptr;break;
    }
    const auto before=f.ram;
    CHECK(f.owner.install(r,m).disposition==Disposition::continue_original);
    CHECK(f.writes==0 && f.reads==0 && f.ram==before); ++cases;
  }
  Fixture f; f.installed(); auto bad=f.memory(); bad.size--;
  CHECK(f.owner.phase({1,1},retirement,bad).disposition==Disposition::stop_dispatch); ++cases;
}
void partial_and_readback() {
  for (unsigned count=0;count<=602;++count) {
    Fixture f; f.fail_write_after=count; f.write_return_false=true;
    CHECK(f.owner.install(f.request(),f.memory()).disposition==Disposition::stop_dispatch);
    CHECK(f.owner.state()==State::failed && f.writes==count);
    const auto before=f.ram;
    CHECK(f.owner.install(f.request(),f.memory()).disposition==Disposition::stop_dispatch);
    CHECK(f.owner.phase({1,1},retirement,f.memory()).disposition==Disposition::stop_dispatch);
    CHECK(f.ram==before && f.writes==count); ++cases;
  }
  for (unsigned count=0;count<=602;++count) {
    Fixture f; f.installed(); f.fail_write_after=count; f.write_return_false=true;
    CHECK(f.owner.phase({1,1},retirement,f.memory()).disposition==Disposition::stop_dispatch);
    CHECK(f.owner.state()==State::failed && f.writes==602+count); ++cases;
  }
  for (unsigned at=1;at<=5;++at) {
    Fixture f; f.fail_read_at=at;
    const auto install=f.owner.install(f.request(),f.memory());
    if (at==1) { CHECK(install.disposition==Disposition::continue_original && f.writes==0); }
    else if (at==2) { CHECK(install.disposition==Disposition::stop_dispatch && f.writes==602); }
    else {
      CHECK(install.outcome==Outcome::installed);
      const auto restore=f.owner.phase({1,1},retirement,f.memory());
      if (at<5) CHECK(restore.disposition==Disposition::stop_dispatch && f.writes==(at==3?602u:1204u));
      else {
        CHECK(restore.outcome==Outcome::restored);
        CHECK(f.owner.finish_battle({1,1},terminal,f.memory()).disposition==Disposition::stop_dispatch);
      }
    }
    ++cases;
  }
  for (unsigned at=1;at<=2;++at) for (unsigned offset: {0u,279u,280u,601u}) {
    Fixture f; f.corrupt_write_at=at; f.corrupt_offset=offset;
    auto result=f.owner.install(f.request(),f.memory());
    if (at==2) { CHECK(result.outcome==Outcome::installed); result=f.owner.phase({1,1},retirement,f.memory()); }
    CHECK(result.disposition==Disposition::stop_dispatch && result.reason==Reject::readback);
    CHECK(f.writes==at*602); ++cases;
  }
}
void lifecycle() {
  for (unsigned mode=0;mode<3;++mode) {
    Fixture f; if (mode==1) f.installed(); if(mode==2) f.restored();
    f.ram.fill(0xDD); const auto before=f.ram; const auto writes=f.writes,reads=f.reads;
    CHECK(f.owner.change_timeline(2).outcome==Outcome::timeline_changed);
    CHECK(f.owner.state()==State::empty && f.owner.timeline()==2 && f.owner.token()==Token{});
    CHECK(f.ram==before && f.writes==writes && f.reads==reads); ++cases;
  }
  Fixture f; f.installed();
  CHECK(f.owner.install(f.request(),f.memory()).outcome==Outcome::already_installed);
  CHECK(f.writes==602);
  CHECK(f.owner.change_timeline(1).disposition==Disposition::continue_owned);
  CHECK(f.owner.install(f.request(2),f.memory()).disposition==Disposition::stop_dispatch);
  CHECK(f.owner.change_timeline(1).disposition==Disposition::stop_dispatch);
  CHECK(f.owner.change_timeline(2).outcome==Outcome::timeline_changed); ++cases;
  for (auto bad: {std::uint64_t{0},std::uint64_t{1}}) {
    Owner owner(2); CHECK(owner.change_timeline(bad).disposition==Disposition::stop_dispatch); ++cases;
  }
  for (unsigned at=1;at<=4;++at) {
    Fixture x; x.reenter_read_at=at;
    auto result=x.owner.install(x.request(),x.memory());
    if(at>2) { CHECK(result.outcome==Outcome::installed); result=x.owner.phase({1,1},retirement,x.memory()); }
    CHECK(result.disposition==Disposition::stop_dispatch && x.attempted_reentry);
    CHECK(x.owner.timeline()==1); ++cases;
  }
  for (unsigned at: {1u,280u,281u,602u}) {
    Fixture x; x.reenter_write_at=at;
    CHECK(x.owner.install(x.request(),x.memory()).disposition==Disposition::stop_dispatch);
    CHECK(x.writes==at && x.attempted_reentry); ++cases;
  }
  Fixture x; x.restored();
  CHECK(x.owner.finish_battle({1,1},terminal,x.memory()).outcome==Outcome::terminal);
  for (Token bad: {Token{0,2},Token{2,2},Token{1,0},Token{1,1}})
    CHECK(x.owner.rearm(bad,next_battle).reason==Reject::token);
  CHECK(x.owner.state()==State::completed); ++cases;
  for (unsigned method=0; method<3; ++method) {
    Fixture retired; retired.restored();
    CHECK(retired.owner.finish_battle({1,1},terminal,retired.memory()).outcome==Outcome::terminal);
    CHECK(retired.owner.rearm({1,2},next_battle).outcome==Outcome::rearmed);
    const Result result = method==0 ? retired.owner.install(retired.request(1),retired.memory()) :
        method==1 ? retired.owner.phase({1,1},retirement,retired.memory()) :
                    retired.owner.finish_battle({1,1},terminal,retired.memory());
    CHECK(result.disposition==Disposition::stop_dispatch && result.reason==Reject::token);
    CHECK(retired.writes==1204); ++cases;
  }
  Owner max(std::numeric_limits<std::uint64_t>::max());
  CHECK(max.change_timeline(1).disposition==Disposition::stop_dispatch); ++cases;
}
}
int main() {
  happy_path(); proof_guards(); identity_and_shape(); partial_and_readback(); lifecycle();
  std::printf("PASS %u synthetic owner cases, %u checks; no game/runtime executed\n",cases,checks);
}
