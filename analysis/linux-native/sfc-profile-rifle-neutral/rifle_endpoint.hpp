#pragma once
#include "rifle_session_adapter.hpp"
#include "../sfc-gundam-rifle-runtime/fixture_gate.hpp"
// Authored neutral-host endpoint; no seed or privately owned Session.
namespace srw3::profile_rifle_neutral {
namespace lifetime=profile_session;namespace reader=rifle_runtime;
namespace model=reader::model;namespace adapter=profile_rifle;
using PendingPublication=adapter::PendingPublication;
using Memory=reader::Memory;
class Endpoint {
    lifetime::Lifetime& lifetime_;
    adapter::Adapter adapter_;
    reader::SourceProof proof_{};model::Binding binding_{};
    reader::FixtureGate fixture_{};
    std::vector<std::uint8_t> rom_,boot_;
    bool source_ready_=false;
    reader::Authority authority(std::uint64_t tick) const noexcept;
public:
    explicit Endpoint(lifetime::Lifetime& life):lifetime_(life),adapter_(life){}
    Endpoint(const Endpoint&)=delete;Endpoint& operator=(const Endpoint&)=delete;
    Endpoint(Endpoint&&)=delete;Endpoint& operator=(Endpoint&&)=delete;
    // May throw on setup/source failure. Nothing is published before all input
    // authentication and allocations finish. True boot, unstarted owner only.
    void prepare_source(const std::vector<std::uint8_t>&,const std::vector<std::uint8_t>&);
    bool source_ready() const noexcept{return source_ready_;}
    bool active() const noexcept{return adapter_.active();}
    bool waiting() const noexcept;
    bool decision_pending()const noexcept{return fixture_.phase()==reader::FixturePhase::waiting||fixture_.phase()==reader::FixturePhase::starting;}
    model::Phase phase() const noexcept{return adapter_.phase();}
    const reader::State& inspection() const noexcept{return adapter_.inspection();}
    void verify_static(Memory) const;
    void restore_request() noexcept{fixture_.restore_request();}
    void buffer_begin() noexcept{fixture_.buffer_begin();}
    void buffer_applied(const unsigned char*,std::size_t);
    void restore_commit(Memory);
    void restore_abort() noexcept{fixture_.restore_abort();}
    void reset() noexcept{fixture_.reset();}
    void original_decision(Memory,const unsigned*,unsigned);
    void admit(Memory,const unsigned*,std::uint64_t);
    void invalidate_progress();
    void evasion(Memory,const unsigned*,std::uint64_t);
    void barrier(Memory,const unsigned*,std::uint64_t);
    void prepare_publication(Memory,const unsigned*,std::uint64_t,PendingPublication&) const;
    void check_pending(const PendingPublication&) const;
    void accept_publication(const PendingPublication&);
    void producer_finish(Memory,const unsigned*,unsigned,std::uint64_t);
    void commit_enter(Memory,const unsigned*,std::uint64_t);
    void commit_finish(Memory,const unsigned*,unsigned,std::uint64_t);
    void scan_enter(Memory,const unsigned*,std::uint64_t);
    void scan_finish(Memory,const unsigned*,unsigned,std::uint64_t);
    void pop_enter(Memory,const unsigned*,std::uint64_t);
    void pop_finish(Memory,const unsigned*,unsigned,std::uint64_t);
    void vm_decoded(Memory,const unsigned*,std::uint64_t);
};
extern const unsigned extra_native_ranges[];
extern const unsigned extra_native_range_count;
}
