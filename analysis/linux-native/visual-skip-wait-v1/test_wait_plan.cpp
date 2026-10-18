#include "wait_plan.h"
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>

using namespace srw3::visual_wait;
static std::uint64_t checks;
static void check(bool good, const char* label) {
    ++checks;
    if (!good) { std::fprintf(stderr, "FAIL %s\n", label); std::exit(1); }
}
static Observation fixture() {
    Observation o;
    o.scope = 1; o.conditions = all_conditions; o.pc = anchor;
    o.cycle = 100; o.stores = 200; o.timeout = 1000000; o.vsync = 10;
    o.distance = 768; o.cpu.gpr[2] = 1; o.cpu.gpr[3] = 0xffffffffu;
    o.cpu.gpr[4] = 11; o.cpu.gpr[29] = 0x801ff000u;
    o.timeout_address = o.cpu.gpr[29] + 16u;
    o.cpu.read_fudge = o.cpu.ld_which = 32;
    return o;
}
static Plan train(Planner& p, Observation& o, unsigned q = 30) {
    Plan plan;
    check(!p.observe(o), "first anchor trains only");
    for (unsigned n = 0; n < stable_passes; ++n) {
        o.cycle += q / 2; ++o.stores; --o.timeout; o.pc = inner; o.cpu.gpr[2] = o.timeout;
        check(!p.observe(o), "inner never compresses");
        o.cycle += q - q / 2; o.pc = anchor; o.cpu.gpr[2] = 1;
        plan = p.observe(o);
        if (n + 1 < stable_passes) check(!plan, "four full passes required");
    }
    return plan;
}
static void bounds() {
    for (unsigned q = 2; q <= max_quantum; ++q) {
        for (unsigned d = 1; d <= 1100; ++d) {
            Planner p; auto o = fixture(); o.distance = d;
            const auto plan = train(p, o, q);
            check(bool(plan) == (d > q), "deadline eligibility");
            if (plan) {
                check(plan.cycles == plan.iterations * q && plan.cycles < d, "whole loops strictly before event");
                check(plan.cycles <= max_advance && plan.iterations < o.timeout, "advance and timeout bound");
                check(plan.scope == o.scope && plan.cycle == o.cycle && plan.stores == o.stores &&
                    plan.timeout_address == o.timeout_address && plan.old_timeout == o.timeout, "exact application precondition");
                check(!p.observe(o), "plan cannot be generated twice from one observation");
            }
        }
    }
    for (unsigned timeout = 6; timeout < 100; ++timeout) {
        Planner p; auto o = fixture(); o.timeout = timeout; o.distance = 1000000;
        const auto plan = train(p, o);
        check(plan && plan.iterations == o.timeout - 1 && plan.cycles == 30 * (o.timeout - 1), "stop at positive timeout one");
    }
    Planner p; auto o = fixture(); o.distance = UINT32_MAX;
    const auto plan = train(p, o);
    check(plan && plan.cycles <= max_advance && plan.cycles + 30 > max_advance, "hard bound");
}
static void rejection() {
    for (unsigned bit = 0; bit < 10; ++bit) {
        Planner p; auto o = fixture(); o.conditions &= ~(1u << bit);
        check(!train(p, o), "each adapter proof mandatory");
    }
    for (unsigned mode = 0; mode < 20; ++mode) {
        Planner p; auto o = fixture(); check(!p.observe(o), "reject seed");
        for (unsigned pass=0;pass<stable_passes-1;++pass) {
            o.pc=inner;o.cycle+=15;++o.stores;--o.timeout;o.cpu.gpr[2]=o.timeout;
            check(!p.observe(o),"negative case warms inner");
            o.pc=anchor;o.cycle+=15;o.cpu.gpr[2]=1;
            check(!p.observe(o),"negative case warms three full passes");
        }
        o.pc = inner; o.cycle += 15; ++o.stores; --o.timeout; o.cpu.gpr[2] = o.timeout;
        if (mode == 0) o.scope = 2;
        if (mode == 1) ++o.mmio;
        if (mode == 2) ++o.stores;
        if (mode == 3) o.timeout_address += 4;
        if (mode == 4) --o.timeout;
        if (mode == 5) ++o.vsync;
        if (mode == 6) o.pc = 0x800fd030u;
        if (mode == 7) o.conditions = 0;
        check(!p.observe(o), "bad inner no plan");
        o.pc = anchor; o.cycle += 15; o.cpu.gpr[2] = 1;
        if (mode == 8) o.cpu.gpr[5]++;
        if (mode == 9) o.cpu.hi++;
        if (mode == 10) o.cpu.lo++;
        if (mode == 11) o.cpu.read_absorb[7]++;
        if (mode == 12) o.cpu.ld_absorb++;
        if (mode == 13) o.cpu.ld_which = 1;
        if (mode == 14) o.cpu.read_fudge = 1;
        if (mode == 15) o.cpu.muldiv_done++;
        if (mode == 16) o.cpu.gte_done++;
        if (mode == 17) o.cpu.gpr[29] = 0x80010000u;
        if (mode == 18) o.cycle = 0;
        if (mode == 19) o.distance = 0;
        check(!p.observe(o), "bad anchor no plan");
    }
    Planner p; auto o = fixture(); check(!p.observe(o), "lifecycle seed");
    p.reset(); check(bool(train(p, o)), "scope reset requires a fresh four-pass proof");
    // Fail closed for unknown proof flags, unsigned wrap, invalid widths, or
    // counter wrap. None of these may yield a usable plan after full training.
    for(unsigned mode=0;mode<8;++mode) {
        Planner rejected;auto bad=fixture();
        if(mode==0)bad.conditions|=1u<<20;
        if(mode==1)bad.scope=0;
        if(mode==2)bad.timeout=0xffffffffu;
        if(mode==3)bad.cpu.gpr[0]=1;
        if(mode==4)bad.cpu.gpr[3]=0;
        if(mode==5)bad.cpu.gpr[29]++;
        if(mode==6)bad.cpu.read_absorb_which=33;
        if(mode==7)bad.cycle=std::numeric_limits<std::uint64_t>::max()-200u;
        check(!train(rejected,bad),"invalid or overflowing proposal refused");
    }
}

// Independent, source-derived instruction/timing reference for the two fixed
// blocks. It retains load give-back state, all GPRs, HI/LO, deadlines, RAM word,
// clocks, and store count. This is an authored fake machine, not guest execution.
struct Machine {
    Observation o = fixture();
    std::uint64_t event_cycle = 1000000;
    unsigned pending = 0;
    bool event_fired = false;
    std::uint32_t events = 0;
    void charge(unsigned n) {
        pending += n;
    }
    void publish() {
        o.cycle += pending; pending=0;
        if (!event_fired && o.cycle >= event_cycle) { event_fired = true; ++events; ++o.vsync; }
    }
    void base() {
        auto& c = o.cpu;
        if (c.read_absorb[c.read_absorb_which]) --c.read_absorb[c.read_absorb_which];
        else charge(1);
    }
    void deps(std::uint32_t mask) { for (unsigned n=1;n<32;++n) if (mask & (1u<<n)) o.cpu.read_absorb[n]=0; }
    void lds() {
        auto& c=o.cpu; const auto w=c.ld_which;
        c.read_absorb[w]=static_cast<std::uint8_t>(c.ld_absorb); c.read_fudge=w;
        c.read_absorb_which=static_cast<std::uint8_t>(c.read_absorb_which | (w&31)); c.ld_which=32;
    }
    void step(std::uint32_t mask) {base();deps(mask);lds();}
    void load(std::uint32_t mask,std::uint32_t value) {
        auto& c=o.cpu; base();deps(mask);if(c.ld_which==2)c.ld_which=0;lds();
        c.read_absorb[c.read_absorb_which]=0;c.read_absorb_which=0;
        const auto fudge=(c.read_fudge>>4)&2u;c.ld_absorb=5;charge(fudge+5);c.ld_which=2;c.gpr[2]=value;
    }
    Observation observation(std::uint32_t pc) const {
        auto result=o;result.pc=pc;
        result.distance=event_fired?0:static_cast<std::uint32_t>(event_cycle-o.cycle);
        return result;
    }
    bool first() {
        load(0x20000000u,o.timeout);step(1);step(4);--o.cpu.gpr[2];
        step(0x20000004u);o.timeout=o.cpu.gpr[2];++o.stores;
        load(0x20000000u,o.timeout);step(1);step(12);step(1);
        publish();return o.cpu.gpr[2]!=o.cpu.gpr[3];
    }
    bool second() {
        step(4);o.cpu.gpr[2]=0x80120000u;load(4,o.vsync);step(1);step(20);
        o.cpu.gpr[2]=o.cpu.gpr[2]<o.cpu.gpr[4]?1:0;step(5);step(1);
        publish();return o.cpu.gpr[2]!=0;
    }
    bool loop() {return first()&&second();}
    void apply(Plan p) {
        check(p.scope==o.scope&&p.cycle==o.cycle&&p.stores==o.stores&&
              p.timeout_address==o.timeout_address&&p.old_timeout==o.timeout,"plan applies at same state");
        o.timeout-=p.iterations;o.stores+=p.iterations;charge(p.cycles);publish();
    }
};
static void equivalence() {
    for (unsigned distance=1;distance<2049;++distance) {
        Machine fast;Planner p;
        // Warm the fixed CPU pipeline first. Cold state is deliberately varied.
        fast.o.cpu.read_absorb[0]=static_cast<std::uint8_t>(distance%5);
        for(unsigned i=0;i<8;++i)check(fast.loop(),"pipeline warmup");
        fast.event_cycle=fast.o.cycle+distance;
        Machine slow=fast;
        unsigned compressions=0;
        for(unsigned n=0;n<1000&&!fast.event_fired;++n) {
            auto plan=p.observe(fast.observation(anchor));
            if(plan) {
                const auto original=fast;
                Machine oracle=original;
                for(unsigned k=0;k<plan.iterations;++k)check(oracle.loop(),"compressed loops continue");
                fast.apply(plan);++compressions;
                check(!fast.event_fired&&!oracle.event_fired,"compression never processes event");
                check(fast.o.cpu==oracle.o.cpu&&fast.o.timeout==oracle.o.timeout&&
                      fast.o.cycle==oracle.o.cycle&&fast.o.stores==oracle.o.stores&&
                      fast.o.vsync==oracle.o.vsync,"whole CPU timing and RAM equivalence");
            }
            if(!fast.first())break;
            check(!p.observe(fast.observation(inner)),"inner observation not compression");
            if(!fast.second())break;
        }
        for(unsigned n=0;n<2000&&!slow.event_fired;++n)if(!slow.loop())break;
        check(fast.event_fired&&slow.event_fired&&fast.events==1&&slow.events==1,"event retained once");
        check(fast.o.cpu==slow.o.cpu&&fast.o.timeout==slow.o.timeout&&fast.o.cycle==slow.o.cycle&&
              fast.o.stores==slow.o.stores&&fast.o.vsync==slow.o.vsync,"event boundary identical after real final loop");
        if(distance>600)check(compressions>0,"long quiet interval exercised compression");
    }
}
int main() { bounds(); rejection(); equivalence(); std::printf("PASS %llu checks\n",static_cast<unsigned long long>(checks)); }
