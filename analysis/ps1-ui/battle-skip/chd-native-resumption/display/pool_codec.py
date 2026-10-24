"""Lossless bounded pool representation; no original asset embedded."""
SIZE=2560
CAPACITY=1024

def encode(raw,capacity=CAPACITY):
 if len(raw)!=SIZE:raise ValueError('exact pool extent')
 out=bytearray()
 for column in range(16):
  values=raw[column::16];i=0
  while i<160:
   j=i+1
   while j<160 and values[j]==values[i]:j+=1
   if len(out)+2>capacity:return None
   out.extend((j-i,values[i]));i=j
 return bytes(out)

def decode(packed):
 if len(packed)>CAPACITY or len(packed)%2:raise ValueError('encoded extent')
 out=bytearray(SIZE);at=0
 for column in range(16):
  row=0
  while row<160:
   if at+2>len(packed):raise ValueError('truncated')
   count,value=packed[at:at+2];at+=2
   if not count or row+count>160:raise ValueError('column bound')
   for i in range(row,row+count):out[column+16*i]=value
   row+=count
 if at!=len(packed):raise ValueError('trailing bytes')
 return bytes(out)

if __name__=='__main__':
 patterns=[bytes(SIZE),bytes([255])*SIZE,bytes(i%16 for i in range(SIZE)),bytes((i//160)%16 for i in range(SIZE))]
 for p in patterns:
  b=encode(p)
  if b is not None:assert decode(b)==p
 assert encode(bytes((i//16)%251 for i in range(SIZE))) is None
 for bad in [b'\x00\x00',b'\xa1\x00',b'\x01',b'']:
  try:decode(bad)
  except ValueError:pass
  else:raise AssertionError('malformed accepted')
 print('lossless synthetic/bounds checks PASS; no native execution')
