#include "voice_guard.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>

namespace {
using srw_voice_v1::Reject;
constexpr std::uint32_t Base = 0x80000000, Text = 0x80182A1C;
constexpr std::uint32_t Config = 0x80140000, Index = 0x8010C304, Rows = 0x8010C610;
struct Span { std::uint32_t address; std::size_t size; };
bool equal(Span a, Span b) { return a.address == b.address && a.size == b.size; }
struct Word { std::uint32_t address, value; };
std::vector<Word> sdk_words() {
    std::vector<Word> words{
        {0x8012590C, 0x1F801800}, {0x80125910, 0x1F801801},
        {0x80125914, 0x1F801802}, {0x80125918, 0x1F801803},
        {0x80123988, 0x1F801C00}, {0x801255C8, 0}, {0x801255F4, 0}, {0x801255F8, 0}
    };
    constexpr std::uint32_t rows[][5] = {
        {1,0,0,1,0}, {2,0,0,1,3}, {9,1,0,1,0}, {11,0,0,1,0},
        {12,0,0,1,0}, {13,0,0,1,2}, {14,0,0,1,1}, {16,0,0,0,0},
        {21,1,1,1,0}, {27,0,1,1,0}
    };
    constexpr std::uint32_t bases[] = {0x8012570C,0x8012578C,0x8012580C,0x8012588C};
    for (const auto& row : rows)
        for (std::size_t i = 0; i < 4; ++i) words.push_back({bases[i] + 4 * row[0], row[i+1]});
    return words;
}

struct Fixture {
    std::vector<std::uint8_t> live = std::vector<std::uint8_t>(0x200000, 0xA5);
    std::vector<std::uint8_t> source;
    mutable std::vector<Span> reads, references;
    Span deny_read{0,0}, deny_reference{0,0};
    bool reject_all_references = false;

    Fixture() {
        put(0x8013BD3C, Config, 4);
        put(Config+20, 0, 4); put(Config+162, 0, 1);
        for (std::uint32_t i = 0; i < 4; ++i) put(Text+128*i, 0xFFFF, 2);
        record(0, 0, 16, 7, 1, 7);
        put(Text+10, 0xFFFF, 2);
        put(Index, 387, 2); put(Index+2, 0, 2); put(Index+4, 3, 2);
        row(0,5,1,0); row(1,7,2,10); row(2,5,3,20);
        for (const auto& word : sdk_words()) put(word.address, word.value, 4);
        seal();
    }
    void put(std::uint32_t address, std::uint32_t value, std::size_t size) {
        for (std::size_t i = 0; i < size; ++i) live[address-Base+i] = std::uint8_t(value >> (8*i));
    }
    void record(std::uint32_t stream, std::uint32_t offset, std::uint32_t command,
                std::uint32_t speaker, std::uint32_t id, std::uint32_t selector) {
        const auto at = Text + stream*128 + offset;
        put(at,command,2); put(at+2,speaker<<6,2);
        put(at+4,(id<<7)|selector,2); put(at+6,0x80170000,4);
    }
    void row(std::uint32_t index, std::uint32_t selector, std::uint32_t duration,
             std::uint32_t relative) {
        const auto at = Rows+5*index;
        put(at,selector|((duration&512)>>2),1);
        put(at+1,19|((duration&448)>>1),1);
        put(at+2,relative&255,1); put(at+3,(relative>>8)&255,1);
        put(at+4,((relative>>16)&3)|((duration&63)<<2),1);
    }
    void seal() { source=live; }
    static bool range(std::uint32_t address, std::size_t size) {
        return address >= Base && address-Base <= 0x200000 && size <= 0x200000-(address-Base);
    }
    static bool read(const void* context, std::uint32_t address, std::uint8_t* out, std::size_t size) {
        if (!context) return false;
        const auto& self = *static_cast<const Fixture*>(context);
        self.reads.push_back({address,size});
        if (equal(self.deny_read,{address,size}) || !range(address,size)) {
            std::memset(out,0,size); // Failure may return zero bytes, even for expected-zero fields.
            return false;
        }
        std::memcpy(out,self.live.data()+address-Base,size);
        return true;
    }
    static bool matches(const void* context, std::uint32_t address, std::size_t size) {
        if (!context) return false;
        const auto& self = *static_cast<const Fixture*>(context);
        self.references.push_back({address,size});
        if (self.reject_all_references || equal(self.deny_reference,{address,size}) || !range(address,size))
            return false;
        return std::memcmp(self.live.data()+address-Base,self.source.data()+address-Base,size)==0;
    }
    srw_voice_v1::Reader reader() const { return {this,read}; }
    srw_voice_v1::Reference reference() const { return {this,matches}; }
};
std::size_t tests=0, passed=0;
void check(bool okay) { ++tests; if (okay) ++passed; }
void run(Fixture& fixture, Reject reason, bool has_voice, bool reference = true) {
    const auto live=fixture.live, source=fixture.source;
    const auto result=srw_voice_v1::qualify(fixture.reader(),reference ? fixture.reference() : srw_voice_v1::Reference{});
    check(result.reason==reason);
    check(result.has_voice==has_voice);
    check(static_cast<bool>(result)==(reason==Reject::none));
    check(fixture.live==live && fixture.source==source);
}
bool seen(const std::vector<Span>& spans, Span wanted) {
    return std::any_of(spans.begin(),spans.end(),[wanted](Span span){ return equal(span,wanted); });
}
bool only_text_reads(const Fixture& fixture) {
    return std::all_of(fixture.reads.begin(),fixture.reads.end(),[](Span span){
        return span.address==0x8013BD3C || span.address==Config+20 || span.address==Config+162 ||
               (span.address>=Text && span.address+span.size<=Text+512);
    });
}
}

int main() {
    check(!static_cast<bool>(srw_voice_v1::qualify({},{})));
    check(srw_voice_v1::qualify({},{}).reason==Reject::unreadable);
    check(srw_voice_v1::qualify({nullptr,Fixture::read},{}).reason==Reject::unreadable);
    {
        Fixture f; run(f,Reject::missing_reference,true,false);
    }
    {
        Fixture f; f.reject_all_references=true; run(f,Reject::source_identity,true);
    }
    {
        Fixture f; run(f,Reject::none,true);
        check(f.references.size()==4);
        check(seen(f.references,{Index,2}) && seen(f.references,{Index+2,2}) &&
              seen(f.references,{Index+4,2}) && seen(f.references,{Rows,15}));
        check(seen(f.reads,{Rows,5}) && seen(f.reads,{Rows+5,5}) && !seen(f.reads,{Rows+10,5}));
        const auto words=sdk_words(); check(words.size()==48);
        for (const auto& word:words)
            check(std::count_if(f.reads.begin(),f.reads.end(),[word](Span span){return equal(span,{word.address,4});})==1);
        // Every successful read can independently fail; failure never mutates data.
        const auto reads=f.reads;
        for (const auto span:reads) {
            Fixture g; g.deny_read=span;
            const auto before=g.live;
            const auto result=srw_voice_v1::qualify(g.reader(),g.reference());
            check(result.reason==Reject::unreadable && !static_cast<bool>(result));
            check(g.live==before);
        }
        for (const auto span:f.references) {
            Fixture g; g.deny_reference=span; run(g,Reject::source_identity,true);
        }
    }
    // Every source-stable SDK word is checked; adjacent mutable words are not.
    for (const auto& word:sdk_words()) {
        Fixture f; f.put(word.address,word.value^1,4); run(f,Reject::sdk_identity,true);
    }
    {
        Fixture f;
        for (std::uint32_t at=0x80125648;at<=0x80125668;at+=4) f.put(at,0xDEADBEEF,4);
        f.put(0x80125924,0x12345678,4); f.put(0x80150E06,0xFFFFFFFF,4);
        f.put(0x80150E88,0xFFFFFFFF,4); f.put(0x801579F2,0xFFFFFF,3);
        run(f,Reject::none,true);
        for (const auto span:f.reads) {
            check(!(span.address>=0x80125648 && span.address<=0x80125668));
            check(!(span.address>=0x80125924 && span.address<=0x80125926));
        }
    }
    // Zero old metadata and SDK memory is not voice evidence. It is also never
    // inspected on the original timer-only branch, including with no reference.
    {
        Fixture f;
        std::fill(f.live.begin()+Index-Base,f.live.begin()+0x80118604-Base,0);
        for (const auto& word:sdk_words()) f.put(word.address,0,4);
        f.seal(); run(f,Reject::voice_count,true);
        f.deny_read={Index,2}; run(f,Reject::unreadable,true);
        f.put(Config+162,2,1); f.put(Config+20,0x80,4);
        f.record(0,0,16,303,511,127); f.reads.clear(); f.references.clear();
        run(f,Reject::none,false,false);
        check(f.references.empty() && only_text_reads(f));
    }
    // Config's two independent timer conditions preserve unrelated encoded IDs.
    for (std::uint32_t command:{16u,17u}) {
        for (std::uint32_t id:{0u,511u}) {
            Fixture f; f.record(0,0,command,7,id,127); f.put(Config+162,2,1);
            run(f,Reject::none,false,false); check(f.references.empty() && only_text_reads(f));
            Fixture g; g.record(0,0,command,303,id,127);
            run(g,Reject::none,false,false); check(g.references.empty() && only_text_reads(g));
        }
        Fixture f; f.record(0,0,command,303,1,7); f.put(Config+20,0x80,4);
        run(f,Reject::none,true);
        Fixture g; g.record(0,0,command,7,1,7); g.put(Config+20,0xFFFFFFFF,4);
        run(g,Reject::none,true);
    }
    {
        Fixture f; f.put(Text,0xFFFF,2); run(f,Reject::none,false,false);
        check(f.references.empty() && only_text_reads(f));
    }
    {
        Fixture f; f.put(Text,15,2); f.put(Text+2,0xFFFF,2); f.put(Text+4,0xFFFF,2);
        run(f,Reject::none,false,false); check(only_text_reads(f));
    }
    // A voice in any stream is required even if earlier streams are timer-only.
    for (std::uint32_t stream=0;stream<4;++stream) {
        Fixture f; f.put(Text,0xFFFF,2); f.record(stream,0,17,7,1,7); f.put(Text+128*stream+10,0xFFFF,2);
        run(f,Reject::none,true);
    }
    {
        Fixture f; f.record(0,0,16,303,511,127); f.record(0,10,17,7,1,7); f.put(Text+20,0xFFFF,2);
        run(f,Reject::none,true);
    }
    // First matching row, masked selector, and full group identity, including tail.
    {
        Fixture f; f.row(0,7,0,0); f.seal(); run(f,Reject::voice_duration,true);
    }
    {
        Fixture f; f.row(1,7,512,139593); f.seal(); run(f,Reject::none,true);
    }
    {
        Fixture f; f.row(1,7,512,139594); f.seal(); run(f,Reject::voice_endpoint,true);
    }
    {
        Fixture f; f.row(1,7,513,0); f.seal(); run(f,Reject::voice_duration,true);
    }
    {
        Fixture f; f.row(1,7,1,0x3FFFF); f.seal(); run(f,Reject::voice_endpoint,true);
    }
    {
        Fixture f; f.record(0,0,16,7,1,127); run(f,Reject::voice_selector,true);
    }
    {
        Fixture f; f.row(1,7,512,0); f.seal(); run(f,Reject::none,true);
    }
    for (std::uint32_t address:{Index,Index+2,Index+4,Rows,Rows+5,Rows+14}) {
        Fixture f; f.live[address-Base]^=1; run(f,Reject::source_identity,true);
    }
    for (std::uint32_t count:{0u,386u,388u,65535u}) {
        Fixture f; f.put(Index,count,2); f.seal(); run(f,Reject::voice_count,true);
    }
    for (std::uint32_t id:{0u,388u,511u}) {
        Fixture f; f.record(0,0,16,7,id,7); run(f,Reject::voice_id,true);
    }
    for (const auto bounds:std::array<std::array<std::uint32_t,2>,5>{{{{0,0}},{{3,2}},{{0,9829}},{{9828,9828}},{{65535,65535}}}}) {
        Fixture f; f.put(Index+2,bounds[0],2); f.put(Index+4,bounds[1],2); f.seal(); run(f,Reject::voice_bounds,true);
    }
    {
        Fixture f; f.record(0,0,16,7,387,127); f.put(Index+774,9827,2); f.put(Index+776,9828,2);
        f.row(9827,127,1,155945); f.seal(); run(f,Reject::none,true);
        check(seen(f.references,{Rows+5*9827,5}));
    }
    // Longest bounded source group and late first match cannot escape its end.
    {
        Fixture f; f.put(Index+4,9828,2);
        for (std::uint32_t i=0;i<9828;++i) f.row(i,6,1,0);
        f.row(9827,7,1,0); f.seal(); run(f,Reject::none,true);
        check(seen(f.references,{Rows,49140}));
        f.record(0,0,16,7,1,5); f.reads.clear(); run(f,Reject::voice_selector,true);
    }
    for (std::uint32_t pointer:{0u,0x7FFFFFFCu,Config+1,0x801FFF60u,0xFFFFFFFCu}) {
        Fixture f; f.put(0x8013BD3C,pointer,4); run(f,Reject::text_stream,false);
    }
    {
        Fixture f; constexpr std::uint32_t edge=0x801FFF5C;
        f.put(0x8013BD3C,edge,4); f.put(edge+20,0,4); f.put(edge+162,2,1);
        run(f,Reject::none,false,false);
    }
    for (std::uint32_t command:{0u,18u,65534u}) {
        Fixture f; f.put(Text,command,2); run(f,Reject::text_stream,false);
    }
    // Read all admitted record bytes; reject truncation/no terminator, including final stream.
    for (std::uint32_t stream=0;stream<4;++stream) {
        Fixture f; f.put(Text,0xFFFF,2);
        for (std::uint32_t off=0;off<128;off+=4) { f.put(Text+stream*128+off,15,2); f.put(Text+stream*128+off+2,0,2); }
        run(f,Reject::text_stream,false,false);
        f.put(Text+stream*128+124,16,2); run(f,Reject::text_stream,false,false);
    }
    {
        Fixture f; f.put(Config+162,2,1);
        for (std::uint32_t off=0;off<120;off+=10) f.record(0,off,16,7,511,127);
        f.put(Text+120,15,2); f.put(Text+122,0,2); f.put(Text+124,0xFFFF,2);
        run(f,Reject::none,false,false);
    }
    {
        Fixture f; f.put(Config+162,2,1);
        for (std::uint32_t off=0;off<110;off+=10) f.record(0,off,17,7,511,127);
        for (std::uint32_t off=110;off<126;off+=4) { f.put(Text+off,15,2); f.put(Text+off+2,0,2); }
        f.put(Text+126,0xFFFF,2); run(f,Reject::none,false,false);
        f.deny_read={Text+112,2}; run(f,Reject::unreadable,false,false);
        f.deny_read={0,0}; f.put(Text+126,15,2); run(f,Reject::text_stream,false,false);
        f.put(Text+126,17,2); run(f,Reject::text_stream,false,false);
    }
    {
        Fixture f; f.put(Text+10,18,2); run(f,Reject::text_stream,true);
    }
    std::printf("tests=%zu passed=%zu failed=%zu\n",tests,passed,tests-passed);
    return tests==passed ? 0 : 1;
}
