        const bool route=[&]() {
#define SRW_ANIMATION_REQUIRE(condition, label) if(!(condition)){admission_.add(AdmissionDecision::label);return false;}
            SRW_ANIMATION_REQUIRE(call_.valid&&call_.operand==animation&&call_.op==0x70&&call_.sub==5&&call_.target==0x800d46d4u, animation_call_reject)
            SRW_ANIMATION_REQUIRE(g[31]==0x800d4708u, animation_ra_reject)
            SRW_ANIMATION_REQUIRE(g[29]+24u==call_.sp, animation_sp_reject)
            SRW_ANIMATION_REQUIRE(r.u(g[29]+16u)==0x80069af4u, animation_saved_ra_reject)
            SRW_ANIMATION_REQUIRE(prefix(7), animation_prefix_reject)
            SRW_ANIMATION_REQUIRE(r.u(stack+24)==0x80011e61u, animation_return_reject)
            SRW_ANIMATION_REQUIRE(confirm_root_==root_generation_, animation_root_reject)
            SRW_ANIMATION_REQUIRE(mapping(r), animation_mapping_reject)
            SRW_ANIMATION_REQUIRE(r.u(0x8013c110u,2)==3, animation_primary_flag_reject)
            SRW_ANIMATION_REQUIRE(r.u(0x8013c108u,2)==2, animation_secondary_flag_reject)
#undef SRW_ANIMATION_REQUIRE
            return true;
        }();
