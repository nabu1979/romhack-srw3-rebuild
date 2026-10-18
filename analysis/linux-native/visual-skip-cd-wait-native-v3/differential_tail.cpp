// Pure fake-host differential trace, no game execution or guest observation.
static unsigned snapshots=0;
static std::uint64_t hash_value;
static void h(std::uint64_t v){for(unsigned i=0;i<8;++i){hash_value^=(v>>(i*8))&255;hash_value*=1099511628211ull;}}
static void obs(const srw3::cd_wait::Observation&o){
 h(o.epoch);h(o.stores);h(o.mmio);h(o.proofs);h(o.counter);h(o.gpu_polls);h(o.gpu_room);
 const auto&k=o.clock;h(k.cycle);h(k.synced);h(k.service);h(k.watchdog);h(k.pc_sample);h(k.timer_tick);h(k.distance);h(k.lag);
 const auto&i=o.irq;h(i.cycle);h(i.last_cycle);h(i.entry);h(i.fast_none);h(i.last_pc);h(i.maintenance);h(i.room);
 for(auto v:o.cpu.gpr)h(v);for(auto v:o.cpu.cop0)h(v);h(o.cpu.hi);h(o.cpu.lo);
 for(auto v:o.cpu.absorb)h(v);h(o.cpu.absorb_which);h(o.cpu.read_fudge);h(o.cpu.ld_which);h(o.cpu.ld_absorb);h(o.cpu.muldiv_done);h(o.cpu.gte_done);
 const auto&w=o.witness;h(w.gpu_pointer);h(w.timer_pointer);h(w.vsync);h(w.deadline);h(w.getter);h(w.status);h(w.timer_sample);for(auto v:w.stack_words)h(v);
}
static void snap(){
 if(!sequence_armed){
  CHECK(sequence==0&&owner==nullptr&&planner.streak_==0&&planner.quantum_==0&&!planner.armed_);
  CHECK(same_observation(planner.previous_,srw3::cd_wait::Observation{}));
 }
 hash_value=1469598103934665603ull;
 h(active);h(busy);h(sequence_armed);h(sequence);h(owner==nullptr?0:owner==&cpu?1:2);
 h(epoch);h(backedges);h(admissible);h(planned);h(applications);h(refused);
 obs(planner.previous_);h(planner.streak_);h(planner.quantum_);h(planner.armed_);
 h(writes);h(clock_reads);h(polls);h(maint);h(entries);h(fast);
 h(psx_cycle_count);h(g_guest_store_count);h(g_mmio_access_count);h(g_debug_last_store_pc);
 for(auto v:cpu.gpr)h(v);for(auto v:cpu.cop0)h(v);h(cpu.hi);h(cpu.lo);
 for(auto v:cpu.read_absorb)h(v);h(cpu.read_absorb_which);h(cpu.read_fudge);h(cpu.ld_which_t);h(cpu.ld_absorb);h(cpu.muldiv_ts_done);h(cpu.gte_ts_done);
 for(auto v:ram){hash_value^=v;hash_value*=1099511628211ull;}
 std::printf("%u %llu\n",snapshots++,(unsigned long long)hash_value);
}
int main(){
 ready();snap();
 // Already reset: unsafe and busy notes must preserve every semantic field.
 for(unsigned i=0;i<8;++i){srw_cd_wait_irq_note(&cpu,edges[i],0);snap();}
 busy=true;for(unsigned i=0;i<4;++i){srw_cd_wait_irq_note(&cpu,0,1);snap();}busy=false;
 srw_cd_wait_native_backedge(&cpu);snap();for(unsigned i=0;i<4;++i){loop();snap();}CHECK(applications==1);
 // All nineteen missing/order/wrong-owner boundaries cancel armed learning.
 for(unsigned k=0;k<19;++k){
  ready();srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<3;++i)loop();
  for(unsigned i=0;i<k;++i)srw_cd_wait_irq_note(&cpu,edges[i],1);
  srw_cd_wait_irq_note(&cpu,edges[k],0);snap();loop();snap();CHECK(!applications);
 }
 ready();srw_cd_wait_native_backedge(&cpu);CPUState other=cpu;
 srw_cd_wait_irq_note(&other,edges[0],1);snap();
 ready();srw_cd_wait_native_backedge(&cpu);srw_cd_wait_irq_note(&cpu,0,1);snap();
 // Busy armed notification, subsequent repeated unarmed busy notifications,
 // then normal recovery and four-loop learning.
 ready();srw_cd_wait_native_backedge(&cpu);busy=true;
 srw_cd_wait_irq_note(&cpu,edges[0],1);snap();srw_cd_wait_irq_note(&cpu,edges[0],0);snap();busy=false;
 srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<4;++i)loop();snap();CHECK(applications==1);
 // Reenter during the actual synchronous commit in the fake clock helper.
 ready();srw_cd_wait_native_backedge(&cpu);reenter_commit=true;
 for(unsigned i=0;i<4;++i)loop();snap();CHECK(applications==1&&!sequence_armed&&!busy);
 srw_cd_wait_irq_note(&cpu,0,0);snap();reenter_commit=false;
 srw_cd_wait_native_backedge(&cpu);snap();
 // A fresh validation rejection and epoch/lifecycle reset retain no learning.
 ready();fail_clock_at=6;srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<4;++i)loop();snap();CHECK(!applications);
 srw_cd_wait_boundary(0);snap();srw_cd_wait_irq_note(&cpu,0,0);snap();
 srw_cd_wait_boundary(1);snap();srw_cd_wait_native_backedge(&cpu);snap();
}
