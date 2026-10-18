#pragma once
#include <stdint.h>
typedef struct CPUState {
 uint32_t gpr[32];
 void (*write_byte)(uint32_t,uint8_t);
} CPUState;
