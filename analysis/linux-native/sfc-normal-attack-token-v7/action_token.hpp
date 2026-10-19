#pragma once
// Private prototype additions; no new license grant.
#include "../sfc-profile-session-production/profile_session.hpp"
#include "../sfc-normal-move-lease-v2/move_lease.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace srw3::normal_attack_token_v7 {
namespace life = profile_session_production;
constexpr bool native_ready = false;
constexpr std::uint32_t before_pc = 0x80069ad4u, after_pc = 0x80069af4u;
struct Memory { const std::uint8_t* bytes=nullptr; std::size_t size=0; };
enum class Error { none, source, memory, frame, sequence, lineage, result, exhausted, move_begin, move_return, move_destination, move_sequence, move_identity, move_geometry, move_record, move_occupancy, move_path, move_result, move_energy, move_logical, move_kind, move_completion, move_record_origin, move_record_destination, move_record_eligibility, move_record_planned, move_record_next, move_record_tick, move_record_cancel, move_record_cursor_refresh, move_record_viewport, move_record_control, move_record_post_mark, move_mark_context };
enum class Stage { idle, selecting, attack_selection_pending, battle_confirmation_pending };
enum class Event { none, created, advanced, discarded, attack_selection_pending, battle_confirmation_pending };
enum class Reason { none, unsupported_path, cancelled, changed_actor, changed_lifetime,
                    card_operation, progress_replaced, movement, reset_or_restore };
struct Receipt { Event event=Event::none; Reason reason=Reason::none; std::uint64_t serial=0; };
bool equal(const Receipt&,const Receipt&) noexcept;
class Source {
    bool verified_=false; std::vector<std::uint8_t> boot_;
    friend Error authenticate(const std::vector<std::uint8_t>&,Source&) noexcept;
    friend class Recognizer;
public: bool verified() const noexcept { return verified_; }
};
Error authenticate(const std::vector<std::uint8_t>&,Source&) noexcept;
struct Pending {
    bool active=false;
    std::uint32_t script=0,operand=0,sp=0,depth=0,logical=0,selected=0,mount=0;
    std::array<std::uint32_t,32> stack{};
    std::uint32_t hover=255,hover_flags=0; bool root_or_02000000=false;
    std::uint32_t menu_value=0,move_x=0,move_y=0,mark_root=0,mark_mode=0;
};
// Read-only diagnostic state, never a restore or admission capability.
struct View {
    Stage stage=Stage::idle; std::uint64_t serial=0,boot=0,progress=0,operation=0,epoch=0;
    std::uint32_t next_script=0,depth=0,vm_sp=0,metadata=0,map=0,actor=0,x=0,y=0;
    std::array<std::uint32_t,32> stack{};
    std::array<std::uint8_t,16> record{};
    bool primary_bound=false,target_bound=false,mount_bound=false,response_bound=false,resource_active=false;
    std::uint32_t selected=0,target=0,tx=0,ty=0,mount=0,response_mount=0,response_action=0;
    std::array<std::uint8_t,16> target_record{};
    Pending pending{};
    bool move_route=false; std::uint32_t move_work=0,move_roster=0;
    normal_move_lease_v2::Lease movement{};
};
bool equal(const View&,const View&) noexcept;
class Recognizer {
    // Borrow the ONE running Lifetime; no seed, ring mutation or battle API.
    const life::Lifetime& life_; const Source source_; View state_{};
    bool source_matches(Memory) const noexcept;
    bool asset_matches(Memory) const noexcept;
    bool same_lifetime() const noexcept;
public:
    Recognizer(const life::Lifetime& lifetime,const Source& source):life_(lifetime),source_(source){}
    Recognizer(const Recognizer&)=delete; Recognizer& operator=(const Recognizer&)=delete;
    Recognizer(Recognizer&&)=delete; Recognizer& operator=(Recognizer&&)=delete;
    const View& view() const noexcept { return state_; }
    // Errors preserve host state/out and require caller fail-stop. Successful
    // discard deliberately revokes a candidate. Neither changes guest or RNG.
    Error before(Memory,const std::uint32_t* g,std::uint32_t pc,Receipt&) noexcept;
    Error after(Memory,const std::uint32_t* g,std::uint32_t pc,Receipt&) noexcept;
    // Host must call BEFORE card/reset/movement effects. No token serialization.
    void invalidate(Reason,Receipt&) noexcept;
    // No consume/qualify/allow_battle API. The final pending point is the
    // original confirm operand 11DCB. Actual battle remains rejected.
};
}
