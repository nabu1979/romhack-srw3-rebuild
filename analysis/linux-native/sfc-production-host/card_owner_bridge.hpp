#pragma once
// Private prototype additions. No new license grant.
#include "../sfc-profile-session-production/profile_session.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace srw3::production_card_bridge {
namespace life=profile_session_production;
constexpr bool runtime_connected=false;
constexpr std::uint32_t before_pc=0x80069ad4u,after_pc=0x80069af4u;
struct Memory {const std::uint8_t* bytes=nullptr;std::size_t size=0;};
enum class Error {none,source,memory,frame,sequence,lineage,lifetime,unsupported,cache,exhausted};
class Source {
public: bool verified() const noexcept{return verified_;}
private:
    bool verified_=false;std::vector<std::uint8_t> boot_;
    friend Error authenticate(const std::vector<std::uint8_t>&,Source&) noexcept;
    friend class Bridge;
};
Error authenticate(const std::vector<std::uint8_t>&,Source&) noexcept;
enum class Event {none,save_started,save_completed,load_started,apply_entered,progress_replaced,load_cancelled,load_completed};
struct Receipt {Event event=Event::none;std::uint64_t operation=0,progress_generation=0;bool replacement_possible=false,progress_replaced=false,bookkeeping_possible=false,caches_usable=true;};
bool equal(const Receipt&,const Receipt&) noexcept;
enum class Stage {idle,saving,reading,applied,outer_return,first_helper,first_return,second_helper,second_return,map_entry,map_branch,map_helper,map_return};
enum class Cancel {none,error_call,prompt_confirm,declined,zero_written,dialog_return,error_return,callee_zero,callee_return};
enum class Save {none,entered,read,merge_entered,merged,serialize_entered,serialized,write_entered,written,zero_written,returned};
struct Pending {bool active=false;std::uint32_t script=0,operand=0,sp=0,depth=0;std::array<std::uint32_t,32> stack{};};
// Inspection only. No restore/deserialization API.
struct View {
    Stage stage=Stage::idle;Cancel cancel=Cancel::none;Save save=Save::none;
    std::uint64_t operation=0,boot=0,progress=0,owner_serial=0;
    std::uint32_t depth=0;std::array<std::uint32_t,32> prefix{};
    life::CardTicket ticket{};sfc_resolution::RngState ring{};
    bool read_valid=false,replacement_possible=false,progress_replaced=false,bookkeeping_possible=false,cache_invalidated=false;
    Pending pending{};
};
bool equal(const View&,const View&) noexcept;
class Bridge {
public:
    // Non-owning reference to the ONE product Lifetime. This class has no boot,
    // Session construction, entropy, storage, seed, or RNG mutation API.
    Bridge(life::Lifetime& lifetime,const Source& source):life_(lifetime),source_(source){}
    Bridge(const Bridge&)=delete;Bridge& operator=(const Bridge&)=delete;
    Bridge(Bridge&&)=delete;Bridge& operator=(Bridge&&)=delete;
    const View& view() const noexcept{return state_;}
    bool active() const noexcept{return state_.stage!=Stage::idle;}
    bool caches_usable() const noexcept{return !active();}
    // Functional seams: called before original primary dispatch and immediately
    // on its matching return. Every error leaves bridge, Lifetime and out intact.
    // On error the native caller MUST stop, never continue original effects.
    Error before(Memory,const std::uint32_t* g,std::uint32_t pc,Receipt&) noexcept;
    Error after(Memory,const std::uint32_t* g,std::uint32_t pc,Receipt&) noexcept;
    // Trusted host obligation, not a guest fact. Bind acknowledgement to operation
    // emitted by progress_replaced. Actual host caches must be cleared first.
    Error acknowledge_cache_invalidation(std::uint64_t operation) noexcept;
    // Also install at every owned native battle entry, including non-VM paths.
    Error guard_battle_entry() const noexcept;
private:
    life::Lifetime& life_;const Source source_;View state_{};
    bool source_matches(Memory) const noexcept;
    bool lifetime_matches() const noexcept;
};
} // namespace srw3::production_card_bridge
