#include "skip_request.h"
#include <stdio.h>
#include <stdlib.h>
static unsigned checks;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"check %u line %d failed\n",checks,__LINE__);exit(1);}}while(0)
#define SAMPLE(r,m,y) srw3_skip_sample(&s,1,2,3,1,1,(r),(m),(y))
int main(void){
 Srw3SkipRequest s={0};
 CHECK(!srw3_skip_begin(&s,0,2,3));CHECK(srw3_skip_begin(&s,1,2,3));
 CHECK(!SAMPLE(0x8000,0x8000,0));CHECK(!srw3_skip_consume(&s,1,2,3)); /* held on entry */
 CHECK(!SAMPLE(0,0,0));CHECK(SAMPLE(0x8000,0x8000,0));CHECK(!SAMPLE(0x8000,0x8000,0));
 CHECK(srw3_skip_consume(&s,1,2,3));CHECK(!srw3_skip_consume(&s,1,2,3));
 CHECK(!SAMPLE(0,0,0));CHECK(!SAMPLE(0x8000,0x8000,0));CHECK(!srw3_skip_begin(&s,1,2,4));
 srw3_skip_reset(&s);CHECK(srw3_skip_begin(&s,1,2,3));CHECK(!SAMPLE(0,0,0));
 CHECK(!SAMPLE(0x8010,0x8010,0));CHECK(!SAMPLE(0x8000,0x8000,0)); /* no new edge */
 CHECK(!SAMPLE(0,0,0));CHECK(!SAMPLE(0x8000,0x8000,1));CHECK(!srw3_skip_consume(&s,1,2,3));
 CHECK(!SAMPLE(0,0,0));CHECK(SAMPLE(0x8000,0x8000,0));
 CHECK(!srw3_skip_consume(&s,1,99,3));CHECK(!s.active); /* wrong battle destroys request */
 for(int which=0;which<5;++which){
  srw3_skip_reset(&s);CHECK(srw3_skip_begin(&s,1,2,3));CHECK(!SAMPLE(0,0,0));CHECK(SAMPLE(0x8000,0x8000,0));
  CHECK(!srw3_skip_sample(&s,which==0?9:1,which==1?9:2,which==2?9:3,which!=3,which!=4,0,0,0));
  CHECK(!s.active);CHECK(!srw3_skip_consume(&s,1,2,3));
 }
 CHECK(srw3_skip_begin(&s,2,2,3));srw3_skip_reset(&s);CHECK(!srw3_skip_consume(&s,2,2,3));
 CHECK(!srw3_skip_begin(NULL,1,2,3));CHECK(!srw3_skip_consume(NULL,1,2,3));
 for(unsigned word=0;word<=65535u;++word){
  srw3_skip_reset(&s);CHECK(srw3_skip_begin(&s,1,2,3));CHECK(!SAMPLE(0,0,0));
  CHECK(SAMPLE((uint16_t)word,(uint16_t)word,0)==(word==SRW3_INPUT_SQUARE));
  srw3_skip_reset(&s);CHECK(srw3_skip_begin(&s,1,2,3));CHECK(!SAMPLE(0,0,0));
  CHECK(SAMPLE(SRW3_INPUT_SQUARE,(uint16_t)word,0)==(word==SRW3_INPUT_SQUARE));
 }
 printf("PASS %u checks\n",checks);return 0;
}
