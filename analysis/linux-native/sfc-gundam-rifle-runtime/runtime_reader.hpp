#pragma once
#include "../sfc-gundam-rifle-owner/gundam_rifle_owner.hpp"
#include "source_proof.hpp"
#include <array>
namespace srw3::rifle_runtime {
namespace model=gundam_rifle_owner;
namespace source=gundam_rifle_source;
struct Memory { const std::uint8_t* bytes=nullptr;std::size_t size=0; };
enum class Error { none,memory,source,fixture,frame,script,identity,neutral,
                   graph,alias,sequence,prepared,model,cleanup };
struct Authority {
    std::uint64_t generation=0,tick=0;
    bool exact_fixture_starting=false,native_verified=false;
};
struct Field {std::uint32_t address=0,value=0,width=0;};
struct Snapshot {std::array<Field,256> fields{};std::size_t count=0;};
struct State {
    model::Owner owner{};model::Token token{};
    model::Admission admission{};
    PreparedRifleSource rifle_source{};
    Snapshot immutable{};model::Digest seal{};
    std::array<std::uint32_t,5> roots{};
    std::uint64_t capture=0,generation=0;
    std::uint32_t outer_sp=0,cleanup_step=0;
    bool scan_entered=false,pop_entered=false;
    std::uint32_t pop_operand=0;
    std::uint32_t action_cleanup_step=0;
};
source::Request request() noexcept;
bool confirmation_checkpoint(Memory) noexcept;
Error admit(Memory,const std::uint32_t* gpr,const Authority&,const SourceProof&,
    const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,State&) noexcept;
Error evasion(Memory,const std::uint32_t*,const Authority&,State&) noexcept;
Error barrier(Memory,const std::uint32_t*,const Authority&,State&) noexcept;
Error publication(Memory,const std::uint32_t*,const Authority&,const State&,State&,model::Publication&) noexcept;
Error producer_finish(Memory,const std::uint32_t*,std::uint32_t,const Authority&,State&) noexcept;
Error commit_enter(Memory,const std::uint32_t*,const Authority&,State&) noexcept;
Error commit_finish(Memory,const std::uint32_t*,std::uint32_t,const Authority&,State&) noexcept;
Error scan_enter(Memory,const std::uint32_t*,const Authority&,State&) noexcept;
Error scan_finish(Memory,const std::uint32_t*,std::uint32_t,const Authority&,State&) noexcept;
Error pop_enter(Memory,const std::uint32_t*,const Authority&,State&) noexcept;
Error pop_finish(Memory,const std::uint32_t*,std::uint32_t,const Authority&,State&) noexcept;
Error vm_decoded(Memory,const std::uint32_t*,const Authority&,State&) noexcept;
}
