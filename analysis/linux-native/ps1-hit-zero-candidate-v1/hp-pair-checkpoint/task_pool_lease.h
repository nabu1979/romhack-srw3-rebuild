// Private authored candidate. Exact original EE90 reset; no result mutation.
#pragma once
#include <array>
#include <cstdint>
#include <cstring>
#include <cstdio>
namespace srw3::map_presentation {
class TaskPoolLease {
public:
 static constexpr std::uint32_t address=0x8018661c;
 static constexpr unsigned count=64,stride=40,bytes=count*stride;
 using Row=std::array<unsigned char,stride>;
 static Row reset(Row r) noexcept {
  const unsigned bit9=r[1]&2;const auto keep28=r[28],keep30=r[30];
  r.fill(0);r[1]=static_cast<unsigned char>(bit9);r[13]=r[15]=1;r[28]=keep28;r[30]=keep30;return r;
 }
 static bool retired(const Row& r) noexcept {
  if(r[25]>1)return false;
  auto expected=reset(r);expected[25]=r[25];return r==expected;
 }
 static bool overlaps(std::uint32_t a,unsigned n) noexcept {
  return n&&std::uint64_t(a)<std::uint64_t(address)+bytes&&std::uint64_t(a)+n>address;
 }
 bool begin(unsigned char* ram,std::size_t n,std::uint64_t epoch) noexcept {
  if(active_||!ram||n!=0x200000||!epoch)return false;
  for(unsigned i=0;i<count;++i)if(ram[address-0x80000000+i*stride]&1)return false;
  owner_=ram;epoch_=epoch;active_=true;live_.fill(false);
  std::memcpy(original_.data(),ram+address-0x80000000,bytes);
  for(unsigned i=0;i<count;++i){Row row;std::memcpy(row.data(),original_.data()+i*stride,stride);row=reset(row);std::memcpy(stable_.data()+i*stride,row.data(),stride);}
  std::memcpy(ram+address-0x80000000,stable_.data(),bytes);return true;
 }
 bool identity(const unsigned char* ram,std::size_t n,std::uint64_t epoch) const noexcept {return active_&&ram==owner_&&n==0x200000&&epoch==epoch_;}
 // Caller has already verified permitted live roots / foreign active exclusion.
 bool observe(unsigned i,bool own_live) noexcept {
  if(!active_||i>=count)return false;
  Row row;std::memcpy(row.data(),owner_+address-0x80000000+i*stride,stride);
  if(own_live){if(!(row[0]&1))return false;live_[i]=true;return true;}
  if(live_[i]){
   // Pinned FF handler resets then writes +25=1; descendants may be reset0.
   // Original retirement must have either exact shape. +28/+30
   // are original-preserved script state; freeze them once retirement is seen.
   if(!retired(row)){auto expected=reset(row);if(row[25]<=1)expected[25]=row[25];for(unsigned j=0;j<stride;++j)if(row[j]!=expected[j]){std::fprintf(stderr,"[srw-task-pool] refuse=retirement_shape row=%u offset=%u actual=%u expected=%u\n",i,j,row[j],expected[j]);break;}return false;}
   std::memcpy(stable_.data()+i*stride,row.data(),stride);live_[i]=false;return true;
  }
  if(std::memcmp(row.data(),stable_.data()+i*stride,stride)){for(unsigned j=0;j<stride;++j)if(row[j]!=stable_[i*stride+j]){std::fprintf(stderr,"[srw-task-pool] refuse=inactive_change row=%u offset=%u actual=%u expected=%u\n",i,j,row[j],stable_[i*stride+j]);break;}return false;}return true;
 }
 bool restore(unsigned char* ram,std::size_t n,std::uint64_t epoch) noexcept {
  if(!identity(ram,n,epoch))return false;
  for(unsigned i=0;i<count;++i)if(live_[i]||!observe(i,false))return false;
  std::memcpy(ram+address-0x80000000,original_.data(),bytes);active_=false;return true;
 }
 bool active()const noexcept{return active_;}
private:
 unsigned char* owner_{};std::uint64_t epoch_{};bool active_{};
 std::array<unsigned char,bytes> original_{},stable_{};std::array<bool,count> live_{};
};
}
