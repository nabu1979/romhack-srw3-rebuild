"""Private source-derived normalizer clone recipe, not game bytes.
Relocates internal branch/jump targets and injects callouts at approved boundaries.
Callouts preserve original registers except the documented hit transformation.
"""
import struct,hashlib
START=0x8007375c;END=0x80073da0
# Each callback returns to the following original instruction, or the relocated
# skip destination supplied in the final map. Original return RA is already saved.
POINTS={'enter':0x800737e0,'decode':0x80073808,'decoded':0x80073818,
        'descriptor':0x80073918,'pixel':0x80073a24,'palette':0x80073d08,
        'complete':0x80073d68}
SKIPS={'decode':0x80073824,'descriptor':0x800739dc,'pixel':0x80073ab8,'palette':0x80073d4c,'fail':0x80073d60}

def emit(source,base,callbacks):
 if len(source)!=END-START or base&3:raise ValueError('exact source extent/alignment')
 if set(callbacks)!=set(POINTS):raise ValueError('all callouts required')
 words=list(struct.unpack('<%dI'%(len(source)//4),source));points={v:k for k,v in POINTS.items()}
 mapping={};cursor=base
 # Branches target callout first, not the original instruction following it.
 for i,w in enumerate(words):
  pc=START+4*i;mapping[pc]=cursor;cursor+=4+(8 if pc in points else 0)
 out=[];receipt=[]
 for i,w in enumerate(words):
  pc=START+4*i;newpc=mapping[pc]
  if pc in points:
   target=callbacks[points[pc]]
   if ((newpc+4)^target)&0xf0000000:raise ValueError('callback region')
   out.extend([0x0c000000|((target>>2)&0x3ffffff),0]);newpc+=8
  changed=w;op=w>>26
  if op in (1,4,5,6,7):
   imm=w&65535;imm=imm-65536 if imm&32768 else imm;t=pc+4+4*imm
   if START<=t<END:target=mapping[t]
   else:raise ValueError('external conditional branch requires explicit thunk')
   delta=(target-newpc-4)//4
   if not -32768<=delta<=32767:raise ValueError('branch range')
   changed=(w&0xffff0000)|(delta&65535)
  elif op in (2,3):
   t=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
   if START<=t<END:changed=(w&0xfc000000)|((mapping[t]>>2)&0x3ffffff)
  # A callout must never displace a delay-slot instruction.
  if pc in points and i:
   previous=words[i-1];p=previous>>26
   if p in (1,2,3,4,5,6,7) or(p==0 and previous&63 in(8,9)):raise ValueError('callout in delay slot')
  out.append(changed);receipt.append((pc,w,newpc,changed))
 blob=struct.pack('<%dI'%len(out),*out)
 # Independently strip actual callouts and reverse actual relocated fields.
 actual=list(struct.unpack('<%dI'%(len(blob)//4),blob));reverse={v:k for k,v in mapping.items()};restored=[]
 for i,original in enumerate(words):
  pc=START+4*i;newpc=mapping[pc];index=(newpc-base)//4
  if pc in points:
   expected=0x0c000000|((callbacks[points[pc]]>>2)&0x3ffffff)
   if actual[index:index+2]!=[expected,0]:raise ValueError('callout readback')
   index+=2;newpc+=8
  w=actual[index];op=w>>26
  if op in (1,4,5,6,7):
   imm=w&65535;imm=imm-65536 if imm&32768 else imm;t=newpc+4+4*imm
   target=reverse[t];delta=(target-pc-4)//4;w=(w&0xffff0000)|(delta&65535)
  elif op in (2,3):
   t=((newpc+4)&0xf0000000)|((w&0x3ffffff)<<2)
   if t in reverse:w=(w&0xfc000000)|((reverse[t]>>2)&0x3ffffff)
  restored.append(w)
 assert struct.pack('<%dI'%len(restored),*restored)==source
 return {'code':blob,'mapping':mapping,'skips':{k:mapping[v] for k,v in SKIPS.items()},'receipt':receipt,
         'source_sha256':hashlib.sha256(source).hexdigest(),'inverse_equal':True,'code_bytes':len(blob)}
