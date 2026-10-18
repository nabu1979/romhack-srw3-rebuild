#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int s_input_override=-1,s_input_frames=3,s_input_override_p2=-1,s_input_frames_p2=4;
static int s_axis_override=0,s_trigger_override=0,s_host_layer=0,s_pad_type_override=-1;
static int s_pad_connected_override[2]={-1,-1};
static uint32_t s_input_route_index=1,s_input_route_count=5,s_input_route_remaining=7;
static int s_input_route_active=0;
static uint64_t s_input_route_start_frame=1000,s_frame_count=9;
#include "debug_input_pending.inc"
static unsigned checks=0;
static void check(int value,const char* label){++checks;if(!value){fprintf(stderr,"FAIL %s\n",label);exit(1);}}
static void unchanged(void){
    check(s_input_frames==3&&s_input_frames_p2==4,"override frame countdown unchanged");
    check(s_input_route_index==1&&s_input_route_count==5&&s_input_route_remaining==7,
          "route index count countdown unchanged");
    check(s_input_route_start_frame==1000&&s_frame_count==9,"scheduled route timeline unchanged");
}
int main(void){
    for(unsigned mask=0;mask<512;++mask){
        s_input_override=(mask&1)?0x7fff:-1;
        s_input_override_p2=(mask&2)?0x7fff:-1;
        s_axis_override=!!(mask&4);s_trigger_override=!!(mask&8);
        s_host_layer=!!(mask&16);s_pad_type_override=(mask&32)?0:-1;
        s_pad_connected_override[0]=(mask&64)?1:-1;
        s_pad_connected_override[1]=(mask&128)?0:-1;
        s_input_route_active=!!(mask&256);
        for(int n=0;n<20;++n){
            check(debug_server_input_override_pending()==!!mask,"pending synthetic source union");
            unchanged();
        }
        check(s_input_override==((mask&1)?0x7fff:-1)&&s_input_override_p2==((mask&2)?0x7fff:-1),
              "override words unchanged");
        check(s_input_route_active==!!(mask&256),"future route not consumed");
    }
    printf("PASS %u checks; actual inserted non-consuming debug query\n",checks);
    return 0;
}
