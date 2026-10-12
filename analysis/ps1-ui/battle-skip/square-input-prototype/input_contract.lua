-- SPDX-License-Identifier: MIT
-- Narrow host-only request model. No game memory access or mutation.
local bit=require('bit');local M={}
function M.fresh(b)return bit.band(b[1],b[2],bit.bnot(b[3]),0xffff)end
local function eligible(c)return c.parameter==0x80011d56 and c.opcode==0x51 and c.sub==1 and c.mode==0 and c.menu==11 and c.row==0 and c.choice==0 and c.identity and c.depth==6 and c.stack[6]==0x800173b1 end
local function prefix(c,p)
 if c.depth<#p then return false end
 for i,v in ipairs(p)do if c.stack[i]~=v then return false end end
 return true
end
function M.new()
 local s={epoch=0,armed=false,owner=nil,request=nil,phase='idle',accepted=0,consumed=0,completed=0,cleared=0,occurrence=0,last_reason='new'}
 function s:clear(reason)
  if self.owner or self.request or self.armed or self.phase~='idle'then self.cleared=self.cleared+1 end
  self.owner=nil;self.request=nil;self.armed=false;self.phase='idle';self.last_reason=reason
 end
 function s:restore()self:clear('restore');self.epoch=self.epoch+1 end
 function s:prompt(c)
  if not eligible(c)then self:clear('prompt context left');return false end
  if self.request then self:clear('decision prompt reentered')end
  if not self.owner or not prefix(c,self.owner.stack)or self.owner.epoch~=self.epoch then
   self:clear('new prompt occurrence');self.occurrence=self.occurrence+1
   self.owner={epoch=self.epoch,occurrence=self.occurrence,stack={}}
   for i,v in ipairs(c.stack)do self.owner.stack[i]=v end
  end
  if bit.band(c.raw[2],0x80)==0 and bit.band(c.mapped[2],0x80)==0 then self.armed=true end
  return true
 end
 function s:admit(c,call)
  if not eligible(c)or not self.owner or self.owner.epoch~=self.epoch or not prefix(c,self.owner.stack)then self:clear('admission context mismatch');return false end
  if self.request or not self.armed or c.synthetic~=0 then return false end
  if c.raw[1]~=0x80 or c.raw[2]~=0x80 or c.mapped[1]~=0x80 or c.mapped[2]~=0x80 or M.fresh(c.raw)~=0x80 or M.fresh(c.mapped)~=0x80 then return false end
  self.accepted=self.accepted+1;self.request={epoch=self.epoch,id=self.accepted,call=call,owner=self.owner};self.armed=false;self.phase='decision_pending';return true
 end
 function s:vm_return(parameter,opcode,value,c,call)
  if not self.request then return end
  if self.request.epoch~=self.epoch or not c.identity or not prefix(c,self.request.owner.stack)then self:clear('return owner or identity mismatch');return end
  if self.phase=='decision_pending'then
   if parameter==0x80011d56 and opcode==0x51 and value==0x5002 and call==self.request.call then self.phase='semantic_pending'else self:clear('decision not confirmed')end
  elseif self.phase=='semantic_pending'then
   if parameter==0x80011d5f and opcode==0x51 and value==0x5001 and c.choice==0 then self.phase='join_pending'else self:clear('semantic not confirmed')end
  end
 end
 function s:dispatch(c)
  if not self.request then
   if self.owner and not eligible(c)then self:clear('unaccepted context left')end
   return
  end
  if self.request.epoch~=self.epoch or not c.identity or not prefix(c,self.request.owner.stack)then self:clear('epoch or outer owner mismatch');return end
  if (self.phase=='await_animation'or self.phase=='animation_armed')and c.parameter==0x80011d56 then self:clear('returned to decision');return end
  if self.phase=='join_pending'and c.parameter==0x80011dfc then self.phase='await_animation'
  elseif self.phase=='await_animation'and c.parameter==0x80011e5d and c.opcode==6 then self.phase='animation_armed' end
 end
 function s:consume(c,supported)
  if not self.request then return false end
  if self.phase~='animation_armed'or self.request.epoch~=self.epoch or not c.identity or not prefix(c,self.request.owner.stack)or c.depth~=7 or c.stack[7]~=0x80011e61 or c.parameter~=0x8001845f or c.opcode~=0x70 then self:clear('adapter owner mismatch');return false end
  if not supported then self:clear('unsupported ordinary-pair guard');return false end
  self.consumed=self.consumed+1;self.request=nil;self.owner=nil;self.armed=false;self.phase='adapter_active';return true
 end
 function s:complete()assert(self.phase=='adapter_active','Only active adapter completes');self.completed=self.completed+1;self:clear('adapter completed')end
 function s:empty()return self.request==nil and self.owner==nil and not self.armed and self.phase=='idle'end
 return s
end
M.eligible=eligible
return M
