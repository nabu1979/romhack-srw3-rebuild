void reset_evidence() noexcept {
    // Invariant: false native_evidence_valid implies planner is already reset.
    // The only observe call is preceded by valid=true; every clear is here.
    // Keep invalidation at every boundary, but do not re-zero an empty planner.
    if(native_evidence_valid)planner.reset();
    native_evidence_valid=false;
    native_evidence_cpu=nullptr;
}
