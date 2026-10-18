#include "fixture_gate.hpp"
#include <algorithm>
#include <limits>
namespace srw3::rifle_runtime {
bool FixtureGate::configure(const Digest& digest) noexcept {
    if(phase_!=FixturePhase::absent||
       !std::any_of(digest.begin(),digest.end(),[](auto v){return v!=0;}))return false;
    expected_=digest;configured_=true;phase_=FixturePhase::idle;return true;
}
void FixtureGate::invalidate_and_advance() noexcept {
    phase_=FixturePhase::invalid;
    if(generation_!=std::numeric_limits<std::uint64_t>::max())++generation_;
}
void FixtureGate::restore_request() noexcept { invalidate_and_advance(); }
void FixtureGate::buffer_begin() noexcept {
    invalidate_and_advance();
    if(configured_&&generation_!=std::numeric_limits<std::uint64_t>::max())phase_=FixturePhase::restoring;
}
void FixtureGate::buffer_applied(const Digest& digest) noexcept {
    if(phase_==FixturePhase::restoring&&digest==expected_)phase_=FixturePhase::applied;
    else phase_=FixturePhase::invalid;
}
void FixtureGate::restore_commit(bool verified) noexcept {
    if(phase_==FixturePhase::applied&&verified)phase_=FixturePhase::waiting;
    else phase_=FixturePhase::invalid;
}
void FixtureGate::restore_abort() noexcept { phase_=FixturePhase::invalid; }
void FixtureGate::reset() noexcept { invalidate_and_advance(); }
void FixtureGate::original_decision(bool owner,std::uint32_t result) noexcept {
    if(phase_==FixturePhase::starting){phase_=FixturePhase::invalid;return;}
    if(phase_!=FixturePhase::waiting)return;
    if(!owner)phase_=FixturePhase::invalid;
    else if(result==0x5003u)phase_=FixturePhase::starting;
    else if(result!=0x5007u)phase_=FixturePhase::invalid;
}
bool FixtureGate::consume(std::uint64_t generation) noexcept {
    if(!generation||generation!=generation_||phase_!=FixturePhase::starting)return false;
    phase_=FixturePhase::consumed;return true;
}
}
