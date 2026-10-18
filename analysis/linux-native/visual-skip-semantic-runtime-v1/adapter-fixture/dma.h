#pragma once
struct DMAChannelDebugState {unsigned active{},chcr{};};
struct DMADebugState {DMAChannelDebugState channels[7]{};};
extern "C" void dma_debug_get_state(DMADebugState*);
