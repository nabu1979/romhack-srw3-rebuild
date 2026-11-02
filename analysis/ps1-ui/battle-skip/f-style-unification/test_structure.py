"""Static emitter checks only. Does not execute MIPS or game code."""
import native_display as n
x=n.emit(0x80200000,0x80220000,0x80204000);rows=x['rows'];assert len(x['code'])==4*len(rows)
# Every generated conditional/control transfer has an explicit safe delay slot;
# every load has a nop load-delay slot. No FPU, cache or privileged instruction.
for i,r in enumerate(rows):
 if r['asm'].startswith('.word'):continue
 w=r['word'];op=w>>26
 assert op in {0,2,3,4,5,9,11,12,13,14,15,35,36,37,40,41,43},hex(w)
 if op in {2,3,4,5} or(op==0 and w&63 in {8,9}):assert i+1<len(rows) and rows[i+1]['word']==0,(r,'branch delay')
 if op in {35,36,37}:assert i+1<len(rows) and rows[i+1]['word']==0,(r,'load delay')
 if op in {2,3}:assert ((r['pc']+4)&0xf0000000)==0x80000000
assert x['state_bytes']==4608
assert n.POOL+2560<=n.META and n.META+n.META_BYTES<=n.RAW
assert n.RAW+64<=n.TOKEN and n.TOKEN+4<=n.STATE_BYTES
assert len(x['code'])+n.STATE_BYTES+782<=0x8000
try:n.emit(0x80200000,0x80200000)
except ValueError:pass
else:raise AssertionError('overlap accepted')
print({'static_structure':'PASS','code_bytes':len(x['code']),'state_bytes':n.STATE_BYTES,'payload_bytes':782,'combined':len(x['code'])+n.STATE_BYTES+782,'native_execution':False})
