#pragma once
// Private authored prototype; no new license grant.
#include "../sfc-profile-session-production/profile_session.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>
namespace srw3::ordinary_saber_producer_v3 {
namespace life=profile_session_production;
constexpr bool native_ready=false;
constexpr std::uint32_t before_pc=0x80069ad4,after_pc=0x80069af4;
struct Memory {const std::uint8_t* bytes=nullptr;std::size_t size=0;};
enum class Error {none,source,memory,frame,sequence,lineage,result,exhausted,receipt};
enum class Stage {idle,writer_pending,selected,start_pending,producer_pending};
enum class Event {none,selected,advanced,discarded,start_pending,producer_pending};
enum class DiscardReason {none,lifecycle_snapshot,weapon_selection,response_changed,
 unexpected_path,start_choice,action_kind,event_condition,menu_cancel};
struct Notice {Event event=Event::none;std::uint64_t serial=0;DiscardReason reason=DiscardReason::none;};
struct Field {std::uint32_t address=0,value=0,width=0;};
struct Snapshot {
 std::array<Field,192> fields{};unsigned count=0;
 std::array<std::uint32_t,2> x{},y{},en{},units{},robots{},pilots{};
};
bool equal(const Snapshot&,const Snapshot&)noexcept;
class Source {
 bool verified_=false;std::vector<std::uint8_t> boot_;
 friend Error authenticate(const std::vector<std::uint8_t>&,Source&)noexcept;
 friend class Gate;
public:bool verified()const noexcept{return verified_;}
};
Error authenticate(const std::vector<std::uint8_t>&,Source&)noexcept;
class Gate;
// Binds the finite real manual writer -> original Start -> first scene-event
// yield -> common producer boundary. Numeric/source eligibility is separate.
class ProducerReceipt {
 const Gate* owner_=nullptr;std::uint64_t serial_=0,boot_=0,progress_=0,operation_=0,epoch_=0;
 friend class Gate;
 friend bool equal(const ProducerReceipt&,const ProducerReceipt&)noexcept;
public:ProducerReceipt()=default;
};
bool equal(const ProducerReceipt&,const ProducerReceipt&)noexcept;
struct View {
 Stage stage=Stage::idle;std::uint64_t serial=0,boot=0,progress=0,operation=0,epoch=0;
 std::uint32_t next=0,sp=0,depth=0,event_flags=0;std::array<std::uint32_t,8> stack{};Snapshot snapshot{};
 bool pending=false;std::uint32_t script=0,operand=0,opcode=0,menu=0;
};
bool equal(const View&,const View&)noexcept;
class Gate {
 const life::Lifetime& life_;const Source source_;View state_{};
 bool source_matches(Memory)const noexcept;
 bool same_lifetime()const noexcept;
 void discard(Notice&,DiscardReason)noexcept;
public:
 Gate(const life::Lifetime& life,const Source& source):life_(life),source_(source){}
 Gate(const Gate&)=delete;Gate&operator=(const Gate&)=delete;
 const View& view()const noexcept{return state_;}
 bool belongs_to(const life::Lifetime& owner)const noexcept{return &owner==&life_;}
 // Call only at the existing original VM handler before/after seam, serialized
 // with card and battle operations. No input polling or guest write is done.
 // Error preserves all host state/output. Unsupported menu paths revoke.
 Error before(Memory,const std::uint32_t* g,std::uint32_t pc,Notice&)noexcept;
 Error after(Memory,const std::uint32_t* g,std::uint32_t pc,Notice&)noexcept;
 void invalidate(Notice&)noexcept;
 Error prepare_producer(ProducerReceipt&)const noexcept;
 Error check_producer(Memory,const std::uint32_t*,const ProducerReceipt&,Snapshot&)const noexcept;
 // No battle begin, publication, RNG mutation, restore or seed API exists.
};
}
