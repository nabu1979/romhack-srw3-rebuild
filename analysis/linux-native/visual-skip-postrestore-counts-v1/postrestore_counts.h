#ifndef SRW_POSTRESTORE_COUNTS_H
#define SRW_POSTRESTORE_COUNTS_H
#include <cstdint>
namespace srw3::visual_game {
struct PostrestoreSummary {
    std::uint64_t immediate{},pending{},completion{};
    bool valid{},incomplete{},capped{};
};
template<std::uint64_t Cap=1000000> class PostrestoreCounts {
    static_assert(Cap>0,"positive bound");
    PostrestoreSummary counts_{};
    bool enabled_{},open_{},valid_{true},completed_{},pending_{};
    std::uint64_t total_{};
    void add(std::uint64_t& value) noexcept {
        if(total_==Cap){counts_.capped=true;valid_=false;return;}
        ++total_;++value;
    }
public:
    void begin(bool enabled) noexcept { *this=PostrestoreCounts{};enabled_=open_=enabled; }
    bool enabled() const noexcept {return enabled_&&open_;}
    void observe(std::uint32_t existing_return) noexcept {
        if(!enabled())return;
        if(completed_){valid_=false;return;}
        if(existing_return==0){pending_=true;add(counts_.pending);}
        else if(existing_return==0x6002u){
            add(pending_?counts_.completion:counts_.immediate);completed_=true;
        }else valid_=false;
    }
    bool finish(bool normal,PostrestoreSummary& result) noexcept {
        if(!enabled())return false;
        open_=false;counts_.incomplete=!normal||!completed_;
        counts_.valid=normal&&completed_&&valid_&&!counts_.capped;
        result=counts_;return true;
    }
};
}
#endif
