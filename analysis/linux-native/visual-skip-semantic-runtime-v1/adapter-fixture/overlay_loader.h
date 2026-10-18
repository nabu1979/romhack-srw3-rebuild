#pragma once
#include <stdint.h>
extern "C" {
void overlay_loader_get_status(int*,int*,int*,char*,int,char*,int,uint32_t*,int,int*,uint32_t*,int*);
void overlay_loader_native_nesting(int*,uint32_t*);
}
