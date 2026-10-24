// Private authored prototype. No new third-party license grant.
#pragma once
#include <array>
#include <cstdint>
#include <cstddef>
#include "task_pool_lease.h"
namespace srw3::map_presentation {
enum class Step { reject, wait, palette_prepare, palette_restore, done, fatal };
struct Side { std::uint16_t actor{},damage{},hp{}; std::uint32_t raw{}; };
// Admission must authenticate ordinary calculation, target resolution and native source.
// This owner never writes HP, results, rewards, resource consumption or the RNG.
class Display {
public:
 Step start(unsigned char*,std::size_t,std::uint64_t,const std::array<Side,2>&,unsigned sides=2,unsigned display_mask=3,unsigned suppressed_impact_mask=0,unsigned recovery_mask=0) noexcept;
 Step tick(unsigned char*,std::size_t,std::uint64_t) noexcept;
 bool palette_done(bool restore) noexcept;
 bool active() const noexcept {return phase_!=Phase::idle&&phase_!=Phase::done;}
 const char* reason() const noexcept {return reason_;}
 unsigned ticks() const noexcept{return ticks_;}
 unsigned side() const noexcept{return side_;}
 bool number_seen() const noexcept{return number_seen_;}
 bool zero_seen() const noexcept{return zero_seen_;}
private:
 enum class Phase {idle,zero,zero_retire,gauge,prepare,number_start,number,restore,retire,done,failed};
 Phase phase_{Phase::idle};unsigned char* m_{};std::uint64_t epoch_{};std::uint32_t pool_{};
 unsigned pool_count_{},side_count_{2},display_mask_{3},recovery_mask_{},side_{},ticks_{},delay_{};bool gauge_seen_{},number_seen_{},zero_seen_{};
 std::array<Side,2> sides_{};std::array<unsigned char,16> results_{};
 std::array<std::uint32_t,6> invariant_addresses_{};
 std::array<unsigned char,108> invariant_bytes_{};
 std::array<unsigned char,4> selected_{};
 std::array<bool,64> owned_{};std::array<unsigned char,64> saved_{};
 TaskPoolLease task_pool_;
 const char* reason_{"none"};
 bool range(std::uint32_t,unsigned)const noexcept;
 std::uint32_t read(std::uint32_t,unsigned=4)const noexcept;
 void write(std::uint32_t,std::uint32_t,unsigned=4) noexcept;
 bool renderer_ready()const noexcept;bool empty()const noexcept;bool enqueue(std::uint32_t)noexcept;
 bool scan(bool&)noexcept;bool unchanged()const noexcept;
 std::uint32_t entry_delta()const noexcept{return (recovery_mask_&(1u<<side_))?sides_[side_].damage:0u-sides_[side_].damage;}
 void lease(bool) noexcept;void setup_side()noexcept;bool begin_side()noexcept;bool source_ok()const noexcept;
 Step fail(const char*)noexcept;
};
}
