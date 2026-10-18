#ifndef SRW_VISUAL_IRQ_COST_CORE_H
#define SRW_VISUAL_IRQ_COST_CORE_H
#include <cstdint>
namespace srw3 { namespace irq_cost {
struct Counters { uint64_t value[6]{}; };
struct Result { bool valid{}; bool normal{}; uint64_t cpu_ns{},delta[6]{},clocks{},errors{}; };
class Core {
    bool active_{},pending_{};
    uint64_t start_{};
    Counters before_{};
    Result result_{};
public:
    bool active() const noexcept {return active_;}
    bool pending() const noexcept {return pending_;}
    void begin(uint64_t now,bool ok,const Counters& counts) noexcept {
        if(active_||pending_){++result_.errors;return;}
        active_=true;start_=now;before_=counts;result_={};result_.clocks=1;
        if(!ok)++result_.errors;
    }
    void close(uint64_t now,bool ok,const Counters& counts) noexcept {
        if(!active_)return;
        active_=false;pending_=true;++result_.clocks;
        if(!ok||now<start_)++result_.errors;
        else result_.cpu_ns=now-start_;
        for(unsigned i=0;i<6;++i){
            if(counts.value[i]<before_.value[i])++result_.errors;
            else result_.delta[i]=counts.value[i]-before_.value[i];
        }
    }
    bool finish(bool normal,Result& out) noexcept {
        if(!pending_)return false;
        result_.normal=normal;result_.valid=normal&&result_.errors==0;
        out=result_;pending_=false;return true;
    }
};
}}
#endif
