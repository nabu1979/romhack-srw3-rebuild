#pragma once
#include "trial_model.hpp"

// Host-only summary of successful model transitions. No guest memory access.
namespace srw3::sfc_gm_saber_trial::outcome {
enum class Event { admitted, cleanup_completed };
struct Summary {
    Route route=Route::none;
    std::uint32_t owned_completed=0;
    std::uint64_t reference_completed=0,cleanup_completed=0;
};
inline bool summarize(const State& state,Event event,Route route,Summary& output) noexcept {
    if(state.policy!=Policy::fixed_pair_gm_saber_counter_v1||route!=Route::owned||
       state.last_epoch!=1||state.last_owned_ticket!=1||state.any_reference_seen||
       state.reference_touched_fixed_actor||state.post_death_reference_completed||state.owned_enemy_retired||state.death_path)
        return false;
    if(event==Event::admitted){
        if(state.phase!=Phase::admitted||state.active.route!=Route::owned||state.active.post_death_reference||
           state.owned_completed||state.terminal!=Terminal::none)return false;
        output={route,0,0,0};return true;
    }
    if(event!=Event::cleanup_completed||state.phase!=Phase::terminal||
       state.terminal!=Terminal::one_owned_complete||state.active.route!=Route::none||state.owned_completed!=1)return false;
    output={route,1,0,1};return true;
}
} // namespace srw3::sfc_gm_saber_trial::outcome
