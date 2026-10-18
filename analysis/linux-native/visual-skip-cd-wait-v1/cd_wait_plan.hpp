#ifndef SRW_CD_WAIT_PLAN_HPP
#define SRW_CD_WAIT_PLAN_HPP
#include "srw_cd_wait_api.h"
#include <array>
#include <cstdint>
namespace srw3::cd_wait {
constexpr std::uint32_t counter_limit=0x003c0000u;
constexpr unsigned checks_per_loop=19, stores_per_loop=5, mmio_per_loop=3;
constexpr unsigned stable_passes=4;
constexpr std::uint32_t max_quantum=2048, max_advance=16384;
enum Proof:std::uint32_t {
    active_lease=1u<<0, exact_native_image=1u<<1, taken_native_backedge=1u<<2,
    ordinary_execution=1u<<3, no_pending_irq=1u<<4, original_accessors=1u<<5,
    plain_ram_words=1u<<6, warm_fetch_tags=1u<<7, identity_clock=1u<<8,
    no_vsync_hle=1u<<9, no_observer_callbacks=1u<<10,
    complete_boundary_invalidation=1u<<11
};
constexpr std::uint32_t all_proofs=(1u<<12)-1;
struct Cpu {
    std::array<std::uint32_t,32> gpr{},cop0{};
    std::uint32_t hi{},lo{};
    std::array<std::uint8_t,33> absorb{};
    std::uint8_t absorb_which{},read_fudge{},ld_which{};
    std::uint32_t ld_absorb{};
    std::uint64_t muldiv_done{},gte_done{};
};
struct Witness {
    std::uint32_t gpu_pointer{},timer_pointer{},vsync{},deadline{},getter{},status{},timer_sample{};
    std::array<std::uint32_t,4> stack_words{}; // SP-8,-12,-16,-24
};
struct Observation {
    std::uint64_t epoch{},stores{},mmio{};
    std::uint32_t proofs{},counter{},gpu_polls{},gpu_room{};
    SrwCdClock clock{}; SrwCdIrq irq{};
    Cpu cpu{}; Witness witness{};
};
struct Plan {
    Observation before{};
    std::uint32_t loops{},cycles{};
    explicit operator bool() const noexcept {return loops!=0;}
};
class Planner {
public:
    void reset() noexcept;
    Plan observe(const Observation&) noexcept;
private:
    Observation previous_{};
    unsigned streak_{};
    std::uint32_t quantum_{};
    bool armed_{};
};
// Used for synchronous pre-mutation revalidation; contains no guest reads.
bool same_observation(const Observation&,const Observation&) noexcept;
}
#endif
