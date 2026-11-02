"""Authored F-style display contract; no original game assets or live-game claim."""
import struct
import native_display as n
x=n.emit(0x80200000,0x80220000,0x80204000)
assert len(x['code'])<=0x1b00 and n.STATE_BYTES<=0x3000
assert n.META+n.META_BYTES<=n.RAW and n.RAW+64<=n.TOKEN<n.STATE_BYTES
# No new renderer or translated choreography: native number/gauge script roots remain.
words=[r['word']for r in x['rows']if not r['asm'].startswith('.word')]
assert not any(w==0x0c000000|((0x80056db8>>2)&0x3ffffff) for w in words), 'old hit-zero SE must not remain'
assert x['code'][x['entries']['miss_script']-0x80200000:x['entries']['miss_script_end']-0x80200000]==n.MISS_SCRIPT
assert n.MISS_SCRIPT==bytes.fromhex('fb0001bf03c0b5c32df580ff')
# Independently rasterize linked 1px atlas runs back into the authored 3x5 glyphs.
d=n.miss_descriptors();assert len(d)==644
canvas={};passes=[]
for off in range(0,len(d),14):
 page,pal,u,v,w,h,ax,ay,link=struct.unpack_from('<HH4BhhH',d,off)
 assert page==5 and pal==13 and u==99 and v in (230,231) and h==1 and 1<=w<=3
 assert link==int(off+14<len(d))
 passes.append(v)
 for dx in range(w):canvas[(7-ax+dx,10-ay)]=2 if v==230 else 1
assert passes==sorted(passes,reverse=True), 'shadow must precede foreground'
expected=('101011101110111','111001001000100','111001001110111','101001000010001','101011101110111')
for y,row in enumerate(expected):
 for xx,value in enumerate(row):
  if value=='1':assert canvas.get((xx,y))==2,(xx,y)
assert set(canvas.values())=={1,2}
assert max(xx for xx,y in canvas)==15 and max(y for xx,y in canvas)==5
print({'f_style_contract':'PASS','code_bytes':len(x['code']),'state_bytes':n.STATE_BYTES,'miss_descriptors':len(d)//14,'game_execution':False})
