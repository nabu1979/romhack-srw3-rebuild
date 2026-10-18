enum class WaitDecision {
    boundaries, anchor_seen, inner_seen, other_edge, busy,
    unsafe_boundary, unsafe_dirty_interp, lease, call_bail, precise, dirty_interp, replay, frozen, conservative, global_idle,
    netplay, selfcheck, cycle_scale, unpublished, device_service, overlay_callback,
    ram, isolated_cache, accessors, stack, plain_word, missing_ram, native_code,
    instruction_cache, planner_wait, plan_ready, revalidation, count
};
constexpr const char* wait_names[]={
    "boundaries","anchor_seen","inner_seen","other_edge","busy",
    "unsafe_boundary","unsafe_dirty_interp","lease","call_bail","precise","dirty_interp","replay","frozen","conservative","global_idle",
    "netplay","selfcheck","cycle_scale","unpublished","device_service","overlay_callback",
    "ram","isolated_cache","accessors","stack","plain_word","missing_ram","native_code",
    "instruction_cache","planner_wait","plan_ready","revalidation"
};
constexpr const char* plan_names[]={
    "invalid_observation","anchor_armed","waiting_anchor","bad_inner","inner_seen",
    "inner_missing","wait_changed","cpu_unstable","quantum_invalid",
    "learning","deadline_short","arithmetic_reject","ready"
};
std::array<std::uint64_t,static_cast<unsigned>(WaitDecision::count)> wait_counts{};
std::array<std::uint64_t,static_cast<unsigned>(Decision::count)> plan_counts{};
static_assert(sizeof(wait_names)/sizeof(*wait_names)==wait_counts.size());
static_assert(sizeof(plan_names)/sizeof(*plan_names)==plan_counts.size());
bool audit_enabled=false;
void increment(std::uint64_t& n) noexcept {if(n<std::numeric_limits<std::uint64_t>::max())++n;}
void record(WaitDecision d) noexcept {if(audit_enabled)increment(wait_counts[static_cast<unsigned>(d)]);}
void report_wait_decisions() noexcept {
    if(!audit_enabled)return;
    std::fputs("[srw-visual-wait-decisions]",stderr);
    for(unsigned i=0;i<wait_counts.size();++i)
        std::fprintf(stderr," %s=%llu",wait_names[i],static_cast<unsigned long long>(wait_counts[i]));
    for(unsigned i=0;i<plan_counts.size();++i)
        std::fprintf(stderr," plan_%s=%llu",plan_names[i],static_cast<unsigned long long>(plan_counts[i]));
    std::fputc('\n',stderr);std::fflush(stderr);
}
