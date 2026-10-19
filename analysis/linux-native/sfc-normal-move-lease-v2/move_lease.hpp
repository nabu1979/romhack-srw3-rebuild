#pragma once
// Private authored candidate validation; no new license grant.
#include <array>
#include <cstdint>
namespace srw3::normal_move_lease_v2 {
constexpr bool native_ready=false;
constexpr std::uint32_t path_base=0x80168618u;
enum class Error {none,sequence,identity,geometry,record,occupancy,path,result,energy};
enum class Phase {idle,captured,cursor,destination,eligible,ready,interpolating,completed,cancelled};
// Functional input copied by a future source-qualified emulation-thread caller.
// This API is neither a guest observer nor an attack/restore capability.
struct Snapshot {
 std::uint32_t actor=0,selected=0,origin_x=0,origin_y=0,dest_x=0,dest_y=0;
 std::uint32_t cursor=path_base,dx=0,dy=0,interpolation_x=0,interpolation_y=0;
 std::uint32_t work_en=0,roster_en=0,cost=255;
 std::array<std::uint8_t,16> record{};
 std::array<std::uint8_t,4096> occupancy{},path{};
};
struct View {
 Phase phase=Phase::idle;
 std::uint32_t actor=0,origin_x=0,origin_y=0,dest_x=0,dest_y=0;
 std::uint32_t work_en=0,roster_en=0,cost=255,length=0,index=0,dx=0,dy=0;
 bool origin_removed=false,movement_completed=false,post_marked=false;
 std::array<std::uint8_t,16> record{};
 std::array<std::uint8_t,4096> occupancy{},path{};
};
bool equal(const View&,const View&) noexcept;
class Lease {
 View state_{};
 Error stable(const Snapshot&,const View&,bool destination,bool path)const noexcept;
public:
 const View& view()const noexcept{return state_;}
 // All failures preserve the complete host state. No API mutates the guest,
 // Session RNG, energy, path, occupancy, or source snapshots.
 Error begin(const Snapshot&)noexcept;
 Error origin_saved(const Snapshot&)noexcept; // after original 88/00 return
 Error destination(const Snapshot&)noexcept; // after 88/02 parameter zero
 Error eligibility(std::uint32_t raw,const Snapshot&)noexcept; // 88/03
 Error planned(const Snapshot&)noexcept; // after 88/04, not just its entry
 Error next(std::uint32_t raw,const Snapshot&)noexcept; // original 88/05
 Error tick(std::uint32_t raw,const Snapshot&)noexcept; // original 88/06
 // After the one source-qualified 88/0A/11 return in this move transaction.
 // Suppression is the captured mode byte bit3, checked by the caller.
 Error post_move_mark(bool suppressed,const Snapshot&)noexcept;
 Error cancel(const Snapshot&)noexcept; // after 88/08, then candidate revoked
 Error unchanged(const Snapshot&)const noexcept;
 void invalidate()noexcept{state_={};}
};
}
