// SPDX-License-Identifier: MIT
// Read-only instrumentation. These host globals are not emulated CPU/game state.
namespace SuperFamicom { void (*naturalObserver)(CPU&,bool)=nullptr; }
static std::ofstream events;
static unsigned observed_frame=0, active_cache=0, active_weapon=0, last_pc=0, last_en=0;
static bool active_call=false, en_initialized=false;
static unsigned commit_boundary_hits=0, en_changes=0;
static const char* classify_event(unsigned pc,bool active,unsigned weapon){
 switch(pc){case 0x979a:return "selection_entry";case 0x97f9:return "resource_gate_entry";case 0x9860:return "local_gate_entry";case 0x98c7:return "callee_entry";case 0x992f:case 0x9933:return active?"callee_return":"";case 0x9884:return "caller_return";case 0x988d:return "reject_write";case 0x98b4:case 0x98b6:return "selection_return";case 0x02d1b2:case 0x02d53c:case 0x02de86:return "consumption_boundary";case 0x99f6:return active&&weapon==34?"candidate_probe":"";case 0x9921:return active&&weapon==34?"accepted_store":"";default:return "";}
}
static void emit_event(const SuperFamicom::CPU& c,const char* kind,bool before,unsigned pc){
 const auto* r=c.wram;unsigned source=word(r,0xe82),index=active_call?active_cache:c.r.x.w;bool valid=index<32&&!(index&1);
 events<<"{\"kind\":\""<<kind<<"\",\"frame\":"<<observed_frame<<",\"before\":"<<(before?"true":"false")<<",\"pc\":"<<pc<<",\"cpu\":{\"pc\":"<<c.r.pc.d<<",\"a\":"<<c.r.a.w<<",\"x\":"<<c.r.x.w<<",\"y\":"<<c.r.y.w<<",\"s\":"<<c.r.s.w<<",\"dp\":"<<c.r.d.w<<",\"p\":"<<(unsigned)(uint8_t)c.r.p<<",\"dbr\":"<<(unsigned)c.r.b<<",\"e\":"<<(unsigned)c.r.e<<"},\"source_index\":"<<source<<",\"active_cache_byte_index\":"<<index<<",\"weapon_id\":"<<(valid?(word(r,0x17c00+index)&0x3ff):65535)<<",\"en1786_unit12\":"<<(unsigned)r[0x1792]<<",\"word0e8c\":"<<word(r,0xe8c)<<",\"selector_0e9b\":"<<word(r,0xe9b)<<",\"word0e88\":"<<word(r,0xe88)<<",\"word0e8a\":"<<word(r,0xe8a);
 events<<",\"dp_word2e\":"<<word(r,(c.r.d.w+0x2e)&0xffff)<<",\"dp_word20\":"<<word(r,(c.r.d.w+0x20)&0xffff);
 if(source<128&&!(source&1))events<<",\"source_word1487\":"<<word(r,0x1487+source)<<",\"source_word1506\":"<<word(r,0x1506+source);
 if(valid){events<<",\"cache\":{\"mount\":"<<word(r,0x17c00+index)<<",\"record01\":"<<word(r,0x17c20+index)<<",\"record45\":"<<word(r,0x17c40+index)<<",\"record67\":"<<word(r,0x17c60+index)<<",\"record89\":"<<word(r,0x17c80+index)<<",\"record1011\":"<<word(r,0x17ca0+index)<<"}";}
 if(std::string(kind)=="callee_entry"&&active_weapon==34){events<<",\"candidate_rows\":[";for(unsigned i=0;i<128;i+=2){if(i)events<<',';events<<"{\"unit_byte_index\":"<<i<<",\"word1306\":"<<word(r,0x1306+i)<<",\"word1506\":"<<word(r,0x1506+i)<<",\"word1586\":"<<word(r,0x1586+i)<<"}";}events<<"]";}
 if(std::string(kind)=="candidate_probe"&&c.r.y.w<128){unsigned y=c.r.y.w;events<<",\"candidate\":{\"unit_byte_index\":"<<y<<",\"word1306\":"<<word(r,0x1306+y)<<",\"word1506\":"<<word(r,0x1506+y)<<",\"word1586\":"<<word(r,0x1586+y)<<"}";}
 if(std::string(kind)=="accepted_store"&&c.r.x.w<128)events<<",\"vector_byte_index\":"<<c.r.x.w<<",\"vector_word\":"<<word(r,0x17d00+c.r.x.w);
 events<<"}\n";
}
static void observe_cpu(SuperFamicom::CPU& mutable_cpu,bool before){
 const auto& c=mutable_cpu;const unsigned pc=before?(unsigned)c.r.pc.d:last_pc; // read-only alias
 if(before){last_pc=pc;if(pc==0x98c7){active_call=true;active_cache=c.r.x.w;active_weapon=active_cache<32?(word(c.wram,0x17c00+active_cache)&0x3ff):65535;}}
 unsigned en=c.wram[0x1792];if(en_initialized&&en!=last_en){en_changes++;emit_event(c,"en_change",before,pc);}last_en=en;en_initialized=true;
 const char* kind=classify_event(pc,active_call,active_weapon);
 if(*kind&&(before||pc==0x988d||pc==0x9921))emit_event(c,kind,before,pc);
 if(before&&std::string(kind)=="consumption_boundary")commit_boundary_hits++;
 if(before&&pc==0x9884)active_call=false;
}
static int observer_selftest(){
 struct T{unsigned pc;bool active;unsigned weapon;const char* expected;};
 for(auto t:{T{0x98c7,false,0,"callee_entry"},T{0x99f6,true,34,"candidate_probe"},T{0x99f6,true,35,""},T{0x99f6,false,34,""},T{0x9933,true,34,"callee_return"},T{0x9933,false,34,""},T{0x02d1b2,false,0,"consumption_boundary"},T{0x8000,true,34,""}})if(std::string(classify_event(t.pc,t.active,t.weapon))!=t.expected)return 12;
 std::cout<<"{\"observer_classifier_selftest\":\"passed\",\"checks\":8,\"emulator_executed\":false}\n";return 0;
}
