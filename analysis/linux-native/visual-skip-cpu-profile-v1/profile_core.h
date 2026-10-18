#ifndef SRW_VISUAL_PROFILE_CORE_H
#define SRW_VISUAL_PROFILE_CORE_H
#include <cstdint>
#include <limits>
namespace srw3 { namespace visual_profile {
enum Category : unsigned { gpu, spu, cd, audio, category_count };
enum Counter : unsigned { gpustat_read, timer_read, counter_count };
struct Snapshot {
    bool valid{true};
    uint64_t total{}, unclassified{}, ns[category_count]{}, calls[category_count]{}, counts[counter_count]{};
    uint64_t clock_calls{}, incomplete{}, errors{};
};
class Core {
    struct Entry { unsigned category{}; uint64_t ticket{}; };
    Entry stack_[32]{};
    unsigned depth_{};
    uint64_t last_{}, start_{}, next_ticket_{};
    bool active_{};
    Snapshot s_{};
    static void add(uint64_t& value,uint64_t n) noexcept {
        const auto max=std::numeric_limits<uint64_t>::max();
        value=n>max-value?max:value+n;
    }
    void error() noexcept { s_.valid=false;add(s_.errors,1); }
    void charge(uint64_t now) noexcept {
        if(now<last_){error();return;}
        auto& bucket=depth_?s_.ns[stack_[depth_-1].category]:s_.unclassified;
        add(bucket,now-last_);last_=now;
    }
public:
    bool active() const noexcept {return active_;}
    void begin(uint64_t now) noexcept {
        // A new interval invalidates all old tickets. Never reuse the sequence.
        s_={};depth_=0;start_=last_=now;active_=true;
    }
    uint64_t enter(unsigned category,uint64_t now) noexcept {
        if(!active_)return 0;
        if(category>=category_count){error();return 0;}
        charge(now);add(s_.calls[category],1);
        if(depth_==32||next_ticket_==UINT64_MAX){error();return 0;}
        const auto ticket=++next_ticket_;
        stack_[depth_++]={category,ticket};return ticket;
    }
    void leave(uint64_t ticket,uint64_t now) noexcept {
        if(!active_||!ticket)return;
        if(!depth_||stack_[depth_-1].ticket!=ticket){error();return;}
        charge(now);--depth_;
    }
    void count(unsigned counter) noexcept {
        if(!active_)return;
        if(counter>=counter_count){error();return;}
        add(s_.counts[counter],1);
    }
    void clock_call() noexcept {if(active_)add(s_.clock_calls,1);}
    void clock_error() noexcept {if(active_)error();}
    Snapshot end(uint64_t now) noexcept {
        if(!active_)return s_;
        charge(now);
        if(now<start_)error();else s_.total=now-start_;
        if(depth_){s_.incomplete=depth_;error();}
        depth_=0;active_=false;return s_;
    }
};
}}
#endif
