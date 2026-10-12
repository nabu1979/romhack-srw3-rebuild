-- SPDX-License-Identifier: MIT
-- Runtime input schema only; no guest API or mutation.
return function(cfg,boot)
 assert(type(boot)=='string'and #boot>0x69d38,'Patched BOOT comparison bytes')
 local function u32(a)
  local i=a-0x80010000+1;local a,b,c,d=boot:byte(i,i+3);assert(d,'Bounded BOOT schema read')
  return a+b*256+c*65536+d*16777216
 end
 local expectedWords={[0x80069d30]=u32(0x80069d30),[0x80069d34]=u32(0x80069d34)}
 local expectedRecords={};local unique=0
 for i=0,70 do
  local a=0x80036ea8+4*i;local record=(a+u32(a))%4294967296
  if expectedRecords[record]==nil then expectedRecords[record]='expected-map-'..i..'.bin';unique=unique+1 end
 end
 assert(unique==69,'Original 71-entry / 69-record schema')
 local function check(source,expected,n,alignment,label)
  assert(type(source)=='table','Declared address map: '..label);local count=0
  for address,value in pairs(source)do
   assert(type(address)=='number'and address%1==0,'Numeric address key required after JSON normalization: '..label)
   assert(address>=0x80000000 and address<0x80200000 and address%alignment==0,'Address bounds/alignment: '..label)
   assert(expected[address]~=nil,'Unknown declared address key: '..label)
   assert(value==expected[address],'Pinned declared address value: '..label);count=count+1
  end
  assert(count==n,'Exact known address-map count: '..label)
  for address,value in pairs(expected)do assert(source[address]==value,'Missing declared address: '..label)end
 end
 check(cfg.preserved_words,expectedWords,2,4,'preserved_words');check(cfg.records,expectedRecords,69,1,'records')
 return {preserved_words=2,records=69,pointer_table_entries=71,address_key_type='number'}
end
