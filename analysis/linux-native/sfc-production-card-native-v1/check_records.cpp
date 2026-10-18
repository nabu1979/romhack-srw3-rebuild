// Private authored validation; no new license grant.
#include "../../public/sfc-card-rng-lifecycle/card_rng_lifecycle.hpp"
#include <fstream>
#include <iterator>
#include <cstdio>
#include <stdexcept>
namespace c=srw3::card_rng;
std::vector<std::uint8_t> read(const char* name){std::ifstream f(name,std::ios::binary);if(!f)throw std::runtime_error("input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int n,char**v){try{if(n!=4)return 2;auto a=read(v[1]),b=read(v[2]),rom=read(v[3]);c::BootRecord one{},two{};c::Source s;c::PreparedBoot expected{};
if(c::decode_record(a.data(),a.size(),one)!=c::Error::none||c::decode_record(b.data(),b.size(),two)!=c::Error::none||one.generation!=1||two.generation!=2||c::authenticate_source(rom,s)!=c::Error::none||c::prepare_boot(s,&one,0,expected)!=c::Error::none)return 3;
c::RecordBytes encoded{};if(c::encode_record(expected.reservation,encoded)!=c::Error::none||b.size()!=encoded.size()||!std::equal(encoded.begin(),encoded.end(),b.begin()))return 4;
std::puts("PASS: generation 1 and 2 valid; second durable reservation exactly follows first candidate state; no seed values emitted");return 0;}catch(...){return 5;}}
