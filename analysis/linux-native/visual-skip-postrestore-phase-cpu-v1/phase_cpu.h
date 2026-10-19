#ifndef SRW_POSTRESTORE_PHASE_CPU_H
#define SRW_POSTRESTORE_PHASE_CPU_H
#include <array>
#include <cstdint>
namespace srw3::visual_game {
enum class PostrestoreBoundary : unsigned {shutdown=0,map_setup=1,map_publish=2,post_map_cleanup=3};
struct PostrestorePhaseSummary {
    std::array<std::uint64_t,4> cpu_ns{};
    unsigned clock_reads{};
    bool valid{},incomplete{},error{};
};
class PostrestorePhaseCpu {
    bool open_{},bad_{};unsigned next_{},reads_{};
    std::array<std::uint64_t,5> times_{};
    template<class Clock> void stamp(Clock&& clock) noexcept {
        if(bad_||next_>=5||reads_>=5){bad_=true;return;}
        std::uint64_t value{};++reads_;
        if(!clock(value)||(next_&&value<times_[next_-1])){bad_=true;return;}
        times_[next_++]=value;
    }
public:
    void begin(bool enabled) noexcept {*this=PostrestorePhaseCpu{};open_=enabled;}
    bool enabled() const noexcept {return open_&&!bad_;}
    template<class Clock> void boundary(PostrestoreBoundary b,Clock&& clock) noexcept {
        if(!enabled())return;
        const unsigned i=static_cast<unsigned>(b);
        // Original shutdown phases may revisit their dispatch while pending.
        if(i==0&&next_==1)return;
        if(i>=4||i!=next_){bad_=true;return;}
        stamp(clock);
    }
    template<class Clock> bool finish(bool normal,Clock&& clock,PostrestorePhaseSummary& s) noexcept {
        if(!open_)return false;
        if(normal&&!bad_&&next_==4)stamp(clock);
        s={};s.clock_reads=reads_;s.incomplete=!normal||next_!=5;s.error=bad_;
        s.valid=normal&&!bad_&&next_==5;
        if(s.valid)for(unsigned i=0;i<4;++i)s.cpu_ns[i]=times_[i+1]-times_[i];
        open_=false;return true;
    }
};
}
#endif
