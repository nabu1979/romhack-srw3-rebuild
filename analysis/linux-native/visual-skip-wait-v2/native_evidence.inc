Observation native_evidence;
const CPUState* native_evidence_cpu=nullptr;
bool native_evidence_valid=false;
void reset_evidence() noexcept {planner.reset();native_evidence_valid=false;native_evidence_cpu=nullptr;}
bool same_observation(const Observation& a,const Observation& b) noexcept {
    return a.scope==b.scope&&a.conditions==b.conditions&&a.pc==b.pc&&
        a.cycle==b.cycle&&a.stores==b.stores&&a.mmio==b.mmio&&
        a.timeout_address==b.timeout_address&&a.timeout==b.timeout&&a.vsync==b.vsync&&
        a.distance==b.distance&&a.cpu==b.cpu;
}
