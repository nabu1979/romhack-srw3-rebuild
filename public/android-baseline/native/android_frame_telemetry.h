#pragma once
#include <cstdint>
// Diagnostic-only totals. Does not read or modify the guest/debug frame counter.
struct SrwAndroidFrameSample {
    bool ready{}; double monotonic_seconds{},window_seconds{},vblank_per_second{},present_per_second{};
    std::uint64_t vblank_total{},present_total{},vblank_delta{},present_delta{};
};
struct SrwAndroidFrameTelemetry {
    std::uint64_t vblanks{},presents{},last_tick{},last_vblanks{},last_presents{}; bool started{};
    void vblank() { ++vblanks; }
    void presented() { ++presents; }
    SrwAndroidFrameSample sample(std::uint64_t now,std::uint64_t frequency) {
        if(!frequency)return {};
        if(!started || now<last_tick) {started=true;last_tick=now;last_vblanks=vblanks;last_presents=presents;return {};}
        if(now-last_tick<frequency)return {};
        SrwAndroidFrameSample s; s.ready=true;s.monotonic_seconds=double(now)/frequency;
        s.window_seconds=double(now-last_tick)/frequency;s.vblank_total=vblanks;s.present_total=presents;
        s.vblank_delta=vblanks-last_vblanks;s.present_delta=presents-last_presents;
        s.vblank_per_second=s.vblank_delta/s.window_seconds;s.present_per_second=s.present_delta/s.window_seconds;
        last_tick=now;last_vblanks=vblanks;last_presents=presents;return s;
    }
};
