#ifndef SRW_VISUAL_WAIT_SURVEY_CORE_H
#define SRW_VISUAL_WAIT_SURVEY_CORE_H
#include <array>
#include <cstdint>
#include <limits>
namespace srw3::wait_survey {
struct Result { std::array<std::uint64_t,5> counts{}; bool valid{},normal{}; };
template<std::uint64_t Limit=std::numeric_limits<std::uint64_t>::max()>
class Core {
    bool active_{},pending_{},valid_{};
    Result result_{};
public:
    bool busy() const noexcept { return active_||pending_; }
    void begin() noexcept {
        if(busy()){valid_=false;return;}
        active_=true;valid_=true;result_={};
    }
    void count(unsigned category) noexcept {
        if(!active_)return;
        if(category>=result_.counts.size()){valid_=false;return;}
        auto& v=result_.counts[category];
        if(v==Limit){valid_=false;return;}
        ++v;
    }
    void close() noexcept {
        if(!active_)return;
        active_=false;pending_=true;
    }
    bool finish(bool normal,Result& out) noexcept {
        if(!pending_)return false;
        result_.normal=normal;result_.valid=normal&&valid_;
        out=result_;pending_=false;return true;
    }
};
}
#endif
