#include "cd_wait_plan.hpp"
#include <algorithm>
#include <limits>
namespace srw3::cd_wait {
namespace {
bool cpu_equal(const Cpu&a,const Cpu&b,bool affine) noexcept {
    for(unsigned i=0;i<32;++i)if((!affine||i!=3)&&a.gpr[i]!=b.gpr[i])return false;
    return a.cop0==b.cop0&&a.hi==b.hi&&a.lo==b.lo&&a.absorb==b.absorb&&
        a.absorb_which==b.absorb_which&&a.read_fudge==b.read_fudge&&
        a.ld_which==b.ld_which&&a.ld_absorb==b.ld_absorb&&
        a.muldiv_done==b.muldiv_done&&a.gte_done==b.gte_done;
}
bool witness_equal(const Witness&a,const Witness&b) noexcept {
    return a.gpu_pointer==b.gpu_pointer&&a.timer_pointer==b.timer_pointer&&
        a.vsync==b.vsync&&a.deadline==b.deadline&&a.getter==b.getter&&
        a.status==b.status&&a.timer_sample==b.timer_sample&&a.stack_words==b.stack_words;
}
bool clock_equal(const SrwCdClock&a,const SrwCdClock&b) noexcept {
    return a.cycle==b.cycle&&a.synced==b.synced&&a.service==b.service&&
        a.watchdog==b.watchdog&&a.pc_sample==b.pc_sample&&a.timer_tick==b.timer_tick&&
        a.distance==b.distance&&a.lag==b.lag;
}
bool irq_equal(const SrwCdIrq&a,const SrwCdIrq&b) noexcept {
    return a.cycle==b.cycle&&a.last_cycle==b.last_cycle&&a.entry==b.entry&&
        a.fast_none==b.fast_none&&a.last_pc==b.last_pc&&
        a.maintenance==b.maintenance&&a.room==b.room;
}
bool valid(const Observation&o) noexcept {
    const auto& c=o.cpu.gpr; const auto&w=o.witness;
    if(!o.epoch||o.proofs!=all_proofs||!o.counter||o.counter>counter_limit+1u||
       c[0]||c[1]!=0x80140000u||c[2]||c[3]!=o.counter-1u||c[4]!=0xffffffffu||
       c[5]!=0x1f801110u||c[6]!=w.status||c[18]!=0x80125924u||c[19]!=2||c[22]||
       c[31]!=0x800feae4u||(c[29]&3u)||c[29]<0x8013c828u||c[29]>0x801ffff0u||
       w.gpu_pointer!=0x1f801814u||w.timer_pointer!=0x1f801110u||w.getter||
       w.status>255||w.status==2||w.status==5||
       (w.deadline^0x80000000u)<(w.vsync^0x80000000u)||
       w.stack_words[0]!=0x800fea24u||w.stack_words[1]!=c[17]||
       w.stack_words[2]!=c[16]||w.stack_words[3]!=w.timer_sample)return false;
    const auto&t=o.clock; const auto&i=o.irq;
    return t.cycle>=t.synced&&t.cycle-t.synced==t.lag&&t.distance&&
        t.timer_tick>t.lag&&t.distance<=t.timer_tick-t.lag&&
        t.service>t.cycle&&t.distance<=t.service-t.cycle&&
        t.watchdog>t.cycle&&t.distance<=t.watchdog-t.cycle&&
        t.pc_sample>t.cycle&&t.distance<=t.pc_sample-t.cycle&&
        i.cycle==t.cycle&&i.last_cycle<t.cycle&&
        i.room==0x3fffu-(i.maintenance&0x3fffu)&&
        o.gpu_polls<1000&&o.gpu_room==999u-o.gpu_polls;
}
bool increased(std::uint64_t before,std::uint64_t after,unsigned delta) noexcept {
    return before<=std::numeric_limits<std::uint64_t>::max()-delta&&after==before+delta;
}
}
bool same_observation(const Observation&a,const Observation&b) noexcept {
    return a.epoch==b.epoch&&a.stores==b.stores&&a.mmio==b.mmio&&
        a.proofs==b.proofs&&a.counter==b.counter&&a.gpu_polls==b.gpu_polls&&
        a.gpu_room==b.gpu_room&&clock_equal(a.clock,b.clock)&&irq_equal(a.irq,b.irq)&&
        cpu_equal(a.cpu,b.cpu,false)&&witness_equal(a.witness,b.witness);
}
void Planner::reset() noexcept {*this=Planner{};}
Plan Planner::observe(const Observation&o) noexcept {
    if(!valid(o)){reset();return {};}
    if(!armed_){previous_=o;armed_=true;return {};}
    const auto&p=previous_;
    const auto q=o.clock.cycle-p.clock.cycle;
    const bool stable=o.clock.cycle>p.clock.cycle&&q<=max_quantum&&q>o.clock.lag&&
        q<p.clock.distance&&p.clock.lag==o.clock.lag&&o.epoch==p.epoch&&
        p.counter<counter_limit+1u&&o.counter==p.counter+1u&&
        increased(p.stores,o.stores,stores_per_loop)&&increased(p.mmio,o.mmio,mmio_per_loop)&&
        increased(p.irq.entry,o.irq.entry,checks_per_loop)&&
        increased(p.irq.fast_none,o.irq.fast_none,checks_per_loop)&&
        p.irq.room>=checks_per_loop&&o.irq.maintenance==p.irq.maintenance+checks_per_loop&&
        p.irq.last_cycle==o.irq.last_cycle&&p.irq.last_pc==o.irq.last_pc&&
        o.gpu_polls==p.gpu_polls+1u&&witness_equal(p.witness,o.witness)&&
        cpu_equal(p.cpu,o.cpu,true)&&(!quantum_||q==quantum_);
    if(!stable){reset();previous_=o;armed_=true;return {};}
    previous_=o;quantum_=static_cast<std::uint32_t>(q);
    if(++streak_<stable_passes)return {};
    std::uint64_t n=(o.clock.distance-1u)/q;
    n=std::min(n,static_cast<std::uint64_t>(max_advance/q));
    n=std::min(n,static_cast<std::uint64_t>(o.gpu_room));
    n=std::min(n,static_cast<std::uint64_t>(o.irq.room/checks_per_loop));
    n=std::min(n,static_cast<std::uint64_t>(counter_limit+1u-o.counter));
    n=std::min(n,(std::numeric_limits<std::uint64_t>::max()-o.stores)/stores_per_loop);
    n=std::min(n,(std::numeric_limits<std::uint64_t>::max()-o.mmio)/mmio_per_loop);
    n=std::min(n,(std::numeric_limits<std::uint64_t>::max()-o.irq.entry)/checks_per_loop);
    n=std::min(n,(std::numeric_limits<std::uint64_t>::max()-o.irq.fast_none)/checks_per_loop);
    n=std::min(n,(std::numeric_limits<std::uint64_t>::max()-o.clock.cycle)/q);
    Plan plan; if(n){plan.before=o;plan.loops=static_cast<std::uint32_t>(n);plan.cycles=static_cast<std::uint32_t>(n*q);}
    reset();return plan;
}
}
