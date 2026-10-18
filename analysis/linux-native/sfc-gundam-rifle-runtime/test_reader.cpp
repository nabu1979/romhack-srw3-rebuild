#include "runtime_reader.hpp"
#include "fixture_gate.hpp"
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <zlib.h>
#include <fstream>
#include <iterator>
#include <iostream>
#include <stdexcept>
using namespace srw3::rifle_runtime;
unsigned checks=0;
void ck(bool v){if(!v)throw std::runtime_error("check "+std::to_string(checks));++checks;}
std::vector<std::uint8_t> file(const char* p){std::ifstream f(p,std::ios::binary);if(!f)throw std::runtime_error("input");return {std::istreambuf_iterator<char>(f),{}};}
unsigned le(const std::vector<std::uint8_t>&b,std::size_t p,unsigned n){ck(p<=b.size()&&n<=b.size()-p);unsigned v=0;for(unsigned k=0;k<n;++k)v|=unsigned(b[p+k])<<(8*k);return v;}
std::vector<std::uint8_t> ram(const std::vector<std::uint8_t>&b){
 ck(b.size()==1440063&&fixed_exchange::sha256(b)=="21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7");
 const unsigned hdr[]={0x50535842,9,0xc4daeb88,0x8013c000,0x1b6950cb,0x1e,0x12,19,0xa4579985};
 for(unsigned i=0;i<9;++i)ck(le(b,4*i,4)==hdr[i]);
 std::size_t p=36;std::vector<std::uint8_t> out;unsigned seen=0;
 for(unsigned i=0;i<19;++i){auto tag=le(b,p,4),flag=le(b,p+4,4),len=le(b,p+8,4);ck(le(b,p+12,4)==0&&tag<32&&!(seen&(1u<<tag))&&flag<=1);seen|=1u<<tag;p+=16;ck(p<=b.size()&&len<=b.size()-p);
  if(tag==2){ck(out.empty());if(flag==0)out.assign(b.begin()+static_cast<std::ptrdiff_t>(p),b.begin()+static_cast<std::ptrdiff_t>(p+len));
   else {ck(len>=4&&le(b,p,4)==0x200000);out.resize(0x200000);uLongf n=out.size();ck(uncompress(out.data(),&n,b.data()+p+4,len-4)==Z_OK&&n==out.size());}}
  p+=len;
 }ck(p==b.size()&&out.size()==0x200000);return out;
}
void put(std::vector<std::uint8_t>&b,unsigned p,unsigned v,unsigned n=1){p-=0x80000000;ck(p<=b.size()&&n<=b.size()-p);for(unsigned k=0;k<n;++k)b[p+k]=static_cast<std::uint8_t>(v>>(8*k));}
unsigned get(const std::vector<std::uint8_t>&b,unsigned p,unsigned n=1){return le(b,p-0x80000000,n);}
// Independent host construction from the authenticated source record, using
// the original writer's bit transfers. No reader expected-value getter is used.
// test_writer_fields.py separately verifies the original instruction operands,
// masks and shifts behind these formulas. This does not execute guest code.
unsigned writer_attributes(const std::vector<std::uint8_t>& boot,std::size_t w){
 const unsigned a=boot.at(w),b=boot.at(w+1),c=boot.at(w+8);
 return (a>>6)|((a&63u)<<2)|((b<<4)&0x100u)|((b>>7)<<9)|
        ((b<<4)&0x400u)|((b<<6)&0x800u)|((b<<11)&0x4000u)|(((c>>4)&1u)<<15);
}
void write_rifle(std::vector<std::uint8_t>& ram,unsigned destination,const std::vector<std::uint8_t>& boot){
 constexpr std::size_t w=0x1da39;
 put(ram,destination+0x2c,2,2);put(ram,destination+0x32,writer_attributes(boot,w),2);
 put(ram,destination+0x36,unsigned(boot.at(w+13))|(unsigned(boot.at(w+14))<<8),2);
 put(ram,destination+0x39,boot.at(w+2)&63u);
 put(ram,destination+0x3d,boot.at(w+9));put(ram,destination+0x3e,boot.at(w+10));
}
void chk(Error e){if(e!=Error::none)throw std::runtime_error("reader error "+std::to_string(static_cast<unsigned>(e)));++checks;}
int main(int argc,char**argv){if(argc!=4&&argc!=5)return 2;try{
 const auto rom=file(argv[1]),boot=file(argv[2]),save=file(argv[3]);auto b=ram(save);Memory m{b.data(),b.size()};
 SourceProof proof;ck(!proof.verified());ck(verify_source_proof(rom,boot,request(),proof)&&proof.verified());ck(confirmation_checkpoint(m));
 const auto& src=proof.prepared_rifle();const auto attrs=writer_attributes(boot,0x1da39);
 ck(src.context_low2==(attrs&3u)&&src.selector_bit8==((attrs>>8)&1u)&&src.absorption_bit9==((attrs>>9)&1u));
 ck(src.source_byte2_low6==(boot.at(0x1da3b)&63u)&&src.range_lower==boot.at(0x1da42)&&src.range_upper==boot.at(0x1da43));
 ck(src.context_low2==0&&src.selector_bit8==1&&src.source_byte2_low6==0&&src.range_lower==1&&src.range_upper==4);
 auto wrong_boot=boot;wrong_boot[0x1da3b]^=1;SourceProof untouched;ck(!verify_source_proof(rom,wrong_boot,request(),untouched)&&!untouched.verified());
 auto bad=b;put(bad,0x8013c0ad,0xfc);ck(!confirmation_checkpoint({bad.data(),bad.size()}));
 Digest d{};d[0]=1;FixtureGate gate;ck(gate.configure(d));gate.restore_request();gate.buffer_begin();gate.buffer_applied(d);gate.restore_commit(true);ck(gate.phase()==FixturePhase::waiting);gate.original_decision(true,0x5007);ck(!gate.starting());gate.original_decision(true,0x5003);ck(gate.starting());ck(!gate.consume(gate.generation()+1));ck(gate.consume(gate.generation()));ck(!gate.consume(gate.generation()));
 for(unsigned what=0;what<4;++what){FixtureGate x;ck(x.configure(d));x.buffer_begin();auto hash=d;if(what==0)hash[1]=1;x.buffer_applied(hash);if(what==1)x.restore_abort();x.restore_commit(what!=2);if(what==3)x.original_decision(true,0x5005);ck(!x.starting());ck(!x.consume(x.generation()));}
 for(bool owner:{false,true})for(unsigned decision:{0x5003u,0x5005u,0x5007u,0u}){FixtureGate x;ck(x.configure(d));x.buffer_begin();x.buffer_applied(d);x.restore_commit(true);x.original_decision(true,0x5003);ck(x.starting());const auto generation=x.generation();x.original_decision(owner,decision);ck(x.phase()==FixturePhase::invalid);ck(!x.consume(generation));}
 State s;model::Binding bind{};bind.rules[0]=1;bind.native_contract[0]=2;bind.cleanup_contract[0]=3;model::resolution::RngState rng{};for(unsigned i=0;i<64;++i)rng.words[i]=static_cast<std::uint16_t>(991u+i*17u);if(argc==5){const auto wire=file(argv[4]);ck(srw3::sfc_rng_wire::decode(wire.data(),wire.size(),rng)==srw3::sfc_rng_wire::Error::none);}ck(s.owner.initialize(model::Policy::explicit_nonlethal_one_shot,bind,rng)==model::Error::none);
 std::array<unsigned,32> g{};g[28]=0x8013bcf0;g[29]=0x801ff000;g[31]=0x80093528;g[2]=0x8009426c;for(unsigned i=0;i<8;++i)g[16+i]=10+i;g[30]=20;const auto entry=g;const unsigned e=g[29],c=e-0x7c0,u=c-0x1f8;
 put(b,e+0x10,0x80069af4,4);put(b,0x8013bf78,0x80011e50,4);
 Authority a{5,1,true,true};chk(admit(m,g.data(),a,proof,rom,boot,s));ck(s.owner.phase()==model::Phase::admitted);
 auto now=[&](){++a.tick;return a;};
 auto prepare=[&](unsigned direction){put(b,c+0x7bc,0x80093528,4);for(unsigned i=0;i<4;++i)put(b,c+0x778+4*i,get(b,0x80052818+4*i,4),4);for(unsigned i=0;i<2;++i){put(b,c+0x770+4*i,i?0x8013c108:0x8013c110,4);put(b,c+0x788+i,255);}
  for(unsigned n=0;n<2;++n){unsigned i=n?1-direction:direction,rob=c+(n?0x380:0x1d0),pil=c+(n?0x710:0x6e0);put(b,rob+0x16,i?800:1500,2);put(b,rob+0x1a,i?800:1500,2);put(b,rob+0x18,i?96:100,2);put(b,rob+0x1c,100,2);put(b,pil+9,100);put(b,rob+0x1a4,0,4);if(!i){write_rifle(b,rob+20,boot);}}
 };
 auto ev=[&](unsigned i){prepare(i);g=entry;g[29]=c;g[31]=0x80094624;g[19]=i;g[20]=1-i;g[4]=c+0x380;g[5]=c+0x710;chk(evasion(m,g.data(),now(),s));};
 prepare(0);g=entry;g[29]=c;g[31]=0x80094624;g[19]=0;g[20]=1;g[4]=c+0x380;g[5]=c+0x710;
 // Each checked weapon field is independently perturbed; rejected boundaries
 // must retain the admitted owner and capture counter. Includes both old errors.
 for(const auto& v:std::array<std::array<unsigned,3>,7>{{{{0x2c,3,2}},{{0x32,attrs^1u,2}},{{0x32,attrs^0x100u,2}},{{0x32,attrs^0x200u,2}},{{0x36,1,2}},{{0x39,4,1}},{{0x3d,2,1}}}}){
  prepare(0);put(b,c+0x1d0+20+v[0],v[1],v[2]);const auto capture=s.capture;
  ck(evasion(m,g.data(),now(),s)==Error::prepared);ck(s.capture==capture&&s.owner.phase()==model::Phase::admitted);
 }
 prepare(0);put(b,c+0x1d0+20+0x3e,0);{const auto capture=s.capture;ck(evasion(m,g.data(),now(),s)==Error::prepared);ck(s.capture==capture);}
 for(unsigned mode=0;mode<2;++mode){prepare(0);put(b,c+0x380+0x1a4,mode?0x80:0x20,4);const auto capture=s.capture;ck(evasion(m,g.data(),now(),s)==Error::prepared);ck(s.capture==capture&&s.owner.phase()==model::Phase::admitted);}
 ev(0);g=entry;g[29]=c-0x38;g[31]=0x80094d40;g[20]=0;g[18]=0x8015a428;g[4]=c+0x1d0;g[5]=1;g[6]=c+0x10;g[7]=0xfb;put(b,g[29]+0x30,0x800947dc,4);put(b,g[29]+0x10,0,4);chk(barrier(m,g.data(),now(),s));
 const unsigned ds[]={0x8015a428,0x801557c0,0x8015d948,0x80156278};for(auto p:ds){put(b,p+0x16,0,2);put(b,p+0x18,0,2);put(b,p+0x1a,0,2);}
 g=entry;g[29]=u;g[31]=0x80094a00;g[21]=0;g[23]=1;g[19]=0x8013c110;g[30]=c+0x380;
 for(const auto& p:std::array<std::array<unsigned,2>,7>{{{{0x1f4,0x80094a00}},{{0x1fc,0x8015d948}},{{0x208,c+0x1d0}},{{0x20c,c+0x6e0}},{{0x210,c+0x380}},{{0x214,c+0x710}},{{0x218,255}}}})put(b,u+p[0],p[1],4);
 put(b,u+0x1c8,255);put(b,0x8013c110,0,2);
 State next;model::Publication pub;chk(publication(m,g.data(),now(),s,next,pub));s=next;ck(pub.s2_damage==725&&pub.flags==2);put(b,pub.result_address,pub.flags,2);put(b,pub.result_address+2,pub.s2_damage,2);put(b,pub.result_address+4,pub.s2_damage,2);
 ev(1);put(b,0x8013c108,0,2);put(b,0x8013c10a,0,2);put(b,0x8013c10c,0,2);g=entry;g[2]=0x6001;chk(producer_finish(m,g.data(),g[31],now(),s));
 put(b,0x8013c114,0,2);put(b,0x8013bf78,0x80011eef,4);put(b,0x8013bf98,2,4);put(b,0x80150d0c,0x80011e8a,4);g=entry;g[2]=0x800957a8;chk(commit_enter(m,g.data(),now(),s));
 put(b,s.roots[1]+30*22+22,75,2);put(b,s.roots[2]+12*22+9,101);put(b,s.roots[4]+0x10a+18*10,9);for(unsigned slot:{10u,62u}){auto p=s.roots[0]+16*slot+4;put(b,p,get(b,p,4)|0x20000000,4);}g[2]=0x6001;chk(commit_finish(m,g.data(),g[31],now(),s));
 auto at_decode=[&](unsigned operand,unsigned depth,unsigned opcode){put(b,0x8013bf78,operand,4);put(b,0x8013bf98,depth,4);put(b,0x8013bf7c,opcode,4);g=entry;g[29]=e+0x18;g[31]=0x80069af4;g[2]=operand;g[3]=opcode;};
 auto decoded=[&](unsigned operand,unsigned depth,unsigned opcode){at_decode(operand,depth,opcode);chk(vm_decoded(m,g.data(),now(),s));};
 decoded(0x80011ef1,2,0x85);
 const auto player=s.roots[0]+16*10,enemy=s.roots[0]+16*62;
 auto unchanged=[&](const State& prior){const auto x=s.owner.rng(),y=prior.owner.rng();ck(s.capture==prior.capture&&s.action_cleanup_step==prior.action_cleanup_step&&s.cleanup_step==prior.cleanup_step&&s.owner.phase()==prior.owner.phase()&&x.words==y.words&&x.byte_pointer==y.byte_pointer);};
 auto rejected_decode=[&](unsigned operand,unsigned opcode){const auto prior=s;at_decode(operand,2,opcode);ck(vm_decoded(m,g.data(),now(),s)!=Error::none);unchanged(prior);};
 rejected_decode(0x80011f3e,0x88);rejected_decode(0x80011f41,0x90);
 {const auto prior=s;put(b,0x8013bf78,0x80011f47,4);g=entry;g[31]=0x8008b74c;ck(scan_enter(m,g.data(),now(),s)==Error::sequence);unchanged(prior);}
 for(const auto& v:std::array<std::array<unsigned,2>,4>{{{{0x8013c13c,62}},{{s.roots[4]+0xa0,8}},{{player,0x04000000}},{{player+4,0x04000000}}}}){
  const auto n=v[0]==player||v[0]==player+4?4u:1u;const auto old=get(b,v[0],n);put(b,v[0],n==4?old^v[1]:v[1],n);rejected_decode(0x80011f3b,0x88);put(b,v[0],old,n);
 }
 decoded(0x80011f3b,2,0x88);ck(s.action_cleanup_step==1);
 rejected_decode(0x80011f3b,0x88);rejected_decode(0x80011f41,0x90);
 // Independently derive the selected original mode1 writer's masks and shift
 // from authenticated BOOT instruction fields. The static Python test verifies
 // their instruction/register semantics; this is host fixture construction.
 auto instruction=[&](unsigned pc){return le(boot,pc-0x80010000+0x800,4);};
 const auto flag_mask=((instruction(0x8007c090)&65535u)<<16)|(instruction(0x8007c094)&65535u);
 const auto head_mask=((instruction(0x8007c098)&65535u)<<16)|(instruction(0x8007c0ac)&65535u);
 const auto action_shift=(instruction(0x8007c0c8)>>6)&31u;
 const auto mode=get(b,0x80011f3c)&15u;
 put(b,player,get(b,player,4)&head_mask,4);put(b,player+4,(get(b,player+4,4)&flag_mask)|((mode&1u)<<action_shift),4);
 for(unsigned actor:{player,enemy})for(unsigned bit=0;bit<32;++bit){const auto old=get(b,actor,4);put(b,actor,old^(1u<<bit),4);rejected_decode(0x80011f3e,0x88);put(b,actor,old,4);}
 for(unsigned address:{player+4,enemy+4})for(unsigned bit=0;bit<32;++bit){const auto old=get(b,address,4);put(b,address,old^(1u<<bit),4);rejected_decode(0x80011f3e,0x88);put(b,address,old,4);}
 for(unsigned address:{0x8013c13cu,s.roots[4]+0xa0}){const auto old=get(b,address);put(b,address,address==0x8013c13cu?62u:8u);rejected_decode(0x80011f3e,0x88);put(b,address,old);}
 decoded(0x80011f3e,2,0x88);ck(s.action_cleanup_step==2);
 rejected_decode(0x80011f3e,0x88);rejected_decode(0x80011f47,0x90);
 // Under the freshly checked neutral branch inputs original88/09 writes none.
 decoded(0x80011f41,2,0x90);ck(s.action_cleanup_step==3);
 rejected_decode(0x80011f3b,0x88);rejected_decode(0x80011f41,0x90);
 put(b,0x8013bf78,0x80011f47,4);g=entry;g[31]=0x8008b74c;chk(scan_enter(m,g.data(),now(),s));g[2]=0x6001;chk(scan_finish(m,g.data(),g[31],now(),s));decoded(0x80011f49,2,0x89);
 auto pop=[&](unsigned operand,unsigned ret,unsigned depth){put(b,0x8013bf78,operand,4);g=entry;g[29]=e+0x18;g[31]=0x80069af4;chk(pop_enter(m,g.data(),now(),s));put(b,0x8013bf78,ret,4);put(b,0x8013bf98,depth,4);g[2]=0xf000;chk(pop_finish(m,g.data(),g[31],now(),s));};
 pop(0x80011f51,0x80011e8a,1);decoded(0x80011e8b,1,0x89);pop(0x80011e95,0x80011375,0);decoded(0x80011376,0,0x12);ck(s.owner.phase()==model::Phase::terminal);
 ck(fixed_exchange::sha256(file(argv[3]))==fixed_exchange::sha256(save));
 std::cout<<"checks="<<checks<<" source_and_checkpoint_readonly=true synthetic_callsite_sequence=true guest_execution=false\n";return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
