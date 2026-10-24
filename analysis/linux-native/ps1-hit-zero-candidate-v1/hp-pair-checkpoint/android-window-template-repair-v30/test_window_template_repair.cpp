#include "window_template_repair.h"
#include <vector>
#include <cassert>
#include <cstdio>
using srw3::map_presentation::WindowTemplateRepair;
int main(){std::vector<unsigned char> m(0x200000,0xa5);auto w=[&](unsigned a,unsigned v){a&=0x1fffff;for(int i=0;i<4;++i)m[a+i]=v>>(i*8);};unsigned a[]={0x80182f1c,0x8017e91c,0x8018ce1c,0x8018881c};for(unsigned i=0;i<4;++i){w(0x8012252c+i*4,a[i]);w(0x80153798+i/2*3796+616+i%2*4,a[i]);}w(0x8013c060,0);WindowTemplateRepair q;assert(q.mark(m.data(),m.size(),7));auto before=m;
assert(q.build(m.data(),m.size(),8,1,0,a[2],false)==-1);assert(m==before);
assert(q.build(m.data(),m.size(),7,1,1,a[2],false)==0);assert(m==before);
assert(q.build(m.data(),m.size(),7,1,0,a[3],false)==-1);assert(m==before);
assert(q.build(m.data(),m.size(),7,1,0,a[2],true)==-1);assert(m==before);
assert(q.build(m.data(),m.size(),7,1,0,a[2],false)==1);assert(q.pending()==11);
for(unsigned p=0;p<m.size();++p){unsigned off=p-(a[2]&0x1fffff);bool fixed=off<17920&&(off%16==3||off%16==7||(off%16>=8&&off%16<=11));if(!fixed)assert(m[p]==before[p]);}
for(unsigned k=0;k<1120;++k){auto*p=m.data()+(a[2]&0x1fffff)+16*k;assert(p[3]==3&&p[7]==0x75);assert((p[8]|p[9]<<8)==(k%40)*8);assert((p[10]|p[11]<<8)==(k/40)*8);}
auto after=m;assert(q.build(m.data(),m.size(),7,1,0,a[2],false)==0);assert(m==after);auto copy=m;assert(q.build(copy.data(),copy.size(),7,1,0,a[2],false)==-1);assert(copy==m);q.timeline_changed(m.data(),8);assert(q.pending()==0);assert(q.build(m.data(),m.size(),8,1,0,a[2],false)==0);assert(m==after);puts("focused template ownership/6byte transform PASS");}
