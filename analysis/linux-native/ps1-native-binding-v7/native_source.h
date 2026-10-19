#pragma once
#include "native_binding.h"
namespace srw3::native_binding {
class Sources {
public:
 Proof check(Memory,std::uint64_t epoch,std::uint32_t site,bool strong) noexcept;
 void invalidate() noexcept { valid_=false; }
private:
 std::uint64_t epoch_{};bool attempted_{},valid_{};
};
}
