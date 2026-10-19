#ifndef SRW_MAP_SETUP_PHASE_CPU_H
#define SRW_MAP_SETUP_PHASE_CPU_H
#include <array>
#include <cstdint>
namespace srw3::visual_game {
enum class MapSetupBoundary : unsigned {initial_map=0,layout_setup=1,resource_sequence=2,final_map=3,complete=4};
struct MapSetupPhaseSummary {
    std::array<std::uint64_t,4> cpu_ns{};
    unsigned clock_reads{};
    bool valid{},incomplete{},error{};
};
class MapSetupPhaseCpu {
    bool open_{},bad_{};unsigned next_{},reads_{};
    std::array<std::uint64_t,5> times_{};
    template<class Clock> void stamp(Clock&& clock) noexcept {
        if(bad_||next_>=5||reads_>=5){bad_=true;return;}
        std::uint64_t value{};++reads_;
        if(!clock(value)||(next_&&value<times_[next_-1])){bad_=true;return;}
        times_[next_++]=value;
    }
public:
    void begin(bool enabled) noexcept {*this=MapSetupPhaseCpu{};open_=enabled;}
    bool enabled() const noexcept {return open_&&!bad_;}
    unsigned markers() const noexcept {return next_;}
    void invalidate() noexcept {if(open_)bad_=true;}
    template<class Clock> void boundary(MapSetupBoundary b,Clock&& clock) noexcept {
        if(!enabled())return;
        const unsigned i=static_cast<unsigned>(b);
        if(i>=5||i!=next_){bad_=true;return;}
        stamp(clock);
    }
    bool finish(bool normal,MapSetupPhaseSummary& s) noexcept {
        if(!open_)return false;
        s={};s.clock_reads=reads_;s.incomplete=!normal||next_!=5;s.error=bad_;
        s.valid=normal&&!bad_&&next_==5;
        if(s.valid)for(unsigned i=0;i<4;++i)s.cpu_ns[i]=times_[i+1]-times_[i];
        open_=false;return true;
    }
};
}
#endif
