#pragma once
#include "trial_model.hpp"

// Optional host-only feature outcome. Reads the existing model, never guest
// memory. Counts come from successful admission/cleanup state transitions:
// at admission all earlier epochs completed; after cleanup this epoch did too.
namespace srw3::sfc_owned_lethal_trial::outcome {
enum class Event { admitted, cleanup_completed };
struct Summary {
    Route route=Route::none;
    std::uint32_t owned_completed=0;
    std::uint64_t reference_completed=0,cleanup_completed=0;
};
inline bool summarize(const State& state,Event event,Route route,Summary& output) noexcept {
    if(route!=Route::owned&&route!=Route::reference)return false;
    if(!state.last_epoch||state.owned_completed>2)return false;
    std::uint64_t completed=state.last_epoch;
    if(event==Event::admitted){
        if(state.phase!=Phase::admitted||state.active.route!=route)return false;
        --completed;
    }else if(event==Event::cleanup_completed){
        if((state.phase!=Phase::idle&&state.phase!=Phase::terminal)||
           state.active.route!=Route::none)return false;
    }else return false;
    if(state.owned_completed>completed)return false;
    output={route,state.owned_completed,completed-state.owned_completed,completed};
    return true;
}
} // namespace srw3::sfc_owned_lethal_trial::outcome
