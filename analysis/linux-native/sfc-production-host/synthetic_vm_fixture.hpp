#pragma once
// Private prototype; no new license grant. Exact existing authored test helper.
// Extracted from the pinned neutral card test, with no game/save payload.
struct Fixture {
 std::vector<std::uint8_t> ram=std::vector<std::uint8_t>(0x200000);std::array<std::uint32_t,32> g{};std::vector<std::uint32_t> stack;
 explicit Fixture(const std::vector<std::uint8_t>&b,unsigned depth=0){
  CHECK(b.size()>=0x800&&b.size()-0x800<=ram.size()-0x10000);std::copy(b.begin()+0x800,b.end(),ram.begin()+0x10000);
  g[16]=0x80010490;g[17]=0x8011dc08;g[28]=0x8013bcf0;g[29]=0x801ffe00;
  for(unsigned i=0;i<depth;++i)stack.push_back(0x80015000+4*i);
 }
 void put(std::uint32_t a,std::uint32_t v,unsigned n=4){const auto o=std::size_t(a-0x80000000u);CHECK(o+n<=ram.size());for(unsigned i=0;i<n;++i)ram[o+i]=static_cast<std::uint8_t>(v>>(8*i));}
 std::uint32_t get(std::uint32_t a,unsigned n=4)const{std::uint32_t v=0;const auto o=std::size_t(a-0x80000000u);for(unsigned i=0;i<n;++i)v|=std::uint32_t(ram[o+i])<<(8*i);return v;}
 void prepare(std::uint32_t pc){put(0x8013bf78,pc+1);put(0x8013bf7c,get(pc,1));sync();}
 void sync(){put(0x8013bf98,static_cast<std::uint32_t>(stack.size()));for(std::size_t i=0;i<stack.size();++i)put(0x80150d08+4*static_cast<std::uint32_t>(i),stack[i]);}
 c::Memory memory()const{return {ram.data(),ram.size()};}
 // This models only the source-proven VM call/return effects and selected return
 // values. It is a synthetic host seam test, never a game interpreter or run.
 void model_return(std::uint32_t pc,std::uint32_t result){
  const auto op=get(pc,1),operand=pc+1;
  if(op>=3&&op<=6){const unsigned width=(op==4||op==6)?4u:2u;auto offset=get(operand,width);if(width==2&&(offset&0x8000u))offset|=0xffff0000u;if(op==5||op==6)stack.push_back(operand+width);put(0x8013bf78,operand+offset);result=0xf000;}
  else if(op==7){const auto table=get(0x80010614);const auto field=table+4*get(operand,1);stack.push_back(operand+1);put(0x8013bf78,field+get(field));result=0xf000;}
  else if(op==8){CHECK(!stack.empty());put(0x8013bf78,stack.back());stack.pop_back();result=0xf000;}
  else if(op==0x53){put(0x8013bf78,operand+1);result=0x6003;}
  else if(op==0x11)put(0x8013c0fd,get(operand,1),1);
  sync();g[2]=result;g[31]=c::after_pc;
 }
 c::Receipt step(c::Bridge&b,std::uint32_t pc,std::uint32_t result=0x6001){
  c::Receipt out;prepare(pc);CHECK(b.before(memory(),g.data(),c::before_pc,out)==c::Error::none);
  model_return(pc,result);CHECK(b.after(memory(),g.data(),c::after_pc,out)==c::Error::none);return out;
 }
};
