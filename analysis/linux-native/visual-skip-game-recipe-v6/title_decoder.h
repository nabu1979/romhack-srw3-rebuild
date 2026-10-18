#ifndef SRW_VISUAL_TITLE_DECODER_H
#define SRW_VISUAL_TITLE_DECODER_H
#include "game_notifications.h"
#include "visual_skip_scope.h"
#include <array>
#include <cstdint>
namespace srw3::visual_game {
using namespace srw3::visual_skip;
struct Memory { const unsigned char* bytes{}; std::uint32_t size{}; };
struct Cpu { const std::uint32_t* g{}; };
struct Host {
    virtual ~Host()=default;
    virtual std::uint64_t timeline() noexcept=0;
    virtual bool active() noexcept=0;
    virtual bool begin(Lease) noexcept=0;
    virtual bool end(Lease) noexcept=0; // Original normal tail only.
    virtual bool cancel(Lease) noexcept=0;
};
enum class Stage {idle,prompt,confirm_return,choice,join,root,animation,active,committing,closed};
struct Status {
    Stage stage{}; Phase policy{}; std::uint64_t epoch{},battle{},generation{};
    bool consumed{},terminal{},output_active{};
};
class Decoder {
public:
    void note(Cpu,Memory,std::uint32_t event,std::uint32_t a,std::uint32_t b,
              bool native_ok,Host&) noexcept;
    bool confirm(Cpu,Memory,std::uint32_t game_synthetic,bool native_ok,Host&) noexcept;
    void cancel(Host&) noexcept;
    Status status() const noexcept;
private:
    struct Packet {
        bool valid{},identity{}; std::uint64_t generation{};
        std::uint32_t raw_word{}; std::array<std::uint16_t,6> bank{};
    } packet_;
    struct Decode {
        bool active{},port_open{},header{},valid_branch{},word{};
        std::uint32_t sp{},ra{},port{},next_port{},raw_word{},status{},id{};
    } input_;
    struct Call {
        bool valid{};std::uint64_t serial{};std::uint32_t operand{},op{},sub{},sp{},target{},depth{};
        std::array<std::uint32_t,7> stack{};
    } call_;
    struct Commit {
        bool valid{};std::uint64_t occurrence{};std::uint32_t sp{},ra{},outer{};
        std::array<std::uint32_t,9> saved{};
    } commit_;
    Coordinator policy_;
    Stage stage_{Stage::idle};
    Lease lease_{};Context context_{};
    std::array<std::uint32_t,6> prefix_{};
    std::uint64_t epoch_{},battle_{},generation_{},call_serial_{},root_generation_{1};
    std::uint64_t prompt_floor_{},confirm_call_{},confirm_root_{};
    std::uint32_t confirm_sp_{};
    bool consumed_{},terminal_{},disabled_{};
    bool sync(Host&) noexcept;
};
}
#endif
