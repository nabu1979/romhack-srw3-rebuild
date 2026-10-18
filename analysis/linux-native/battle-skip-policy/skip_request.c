#include "skip_request.h"
#include <string.h>
void srw3_skip_reset(Srw3SkipRequest *s) { if (s) memset(s,0,sizeof(*s)); }
int srw3_skip_begin(Srw3SkipRequest *s,uint64_t e,uint64_t b,uint64_t p) {
    if (!s || s->active || !e || !b || !p) return 0;
    srw3_skip_reset(s); s->epoch=e;s->battle=b;s->prompt=p;s->active=1;return 1;
}
static int match(const Srw3SkipRequest *s,uint64_t e,uint64_t b,uint64_t p) {
    return s && s->active && s->epoch==e && s->battle==b && s->prompt==p;
}
int srw3_skip_sample(Srw3SkipRequest *s,uint64_t e,uint64_t b,uint64_t p,
                    int eligible,int identity,uint16_t raw,uint16_t mapped,uint16_t synthetic) {
    if (!match(s,e,b,p) || !eligible || !identity) {srw3_skip_reset(s);return 0;}
    if(s->requested || s->consumed) return 0;
    int held=((raw|mapped)&SRW3_INPUT_SQUARE)!=0;
    int fresh=held && !s->square_down;
    s->square_down=(uint8_t)held;
    if (!held && synthetic==0) s->armed=1;
    if(s->armed && fresh && raw==SRW3_INPUT_SQUARE && mapped==SRW3_INPUT_SQUARE && synthetic==0) {
        s->requested=1;return 1;
    }
    return 0;
}
int srw3_skip_consume(Srw3SkipRequest *s,uint64_t e,uint64_t b,uint64_t p) {
    if(!match(s,e,b,p)) {srw3_skip_reset(s);return 0;}
    if(!s->requested || s->consumed) return 0;
    s->requested=0;s->consumed=1;return 1;
}
