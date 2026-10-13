-- SPDX-License-Identifier: MIT
-- Existing LuaJIT executable only. No emulator, guest code, build, or download.
local calls=tonumber(arg[1]or'30000');assert(calls and calls>=11212 and calls<=50000,'finite call range')
local use_ffi=arg[2]=='ffi'
dofile(assert(os.getenv('PHASE83_ROOT'))..'/test_ch6_stream.lua')
local first_error
local callback
if use_ffi then
 local ffi=require('ffi')
 callback=ffi.cast('bool (*)(uint32_t, size_t, const char *)',function(i,width,cause)
  local ok,err=pcall(phase83_step,tonumber(i))
  if not ok then first_error={call=tonumber(i),error=tostring(err)}end
  return true
 end)
end
for i=1,calls do
 if use_ffi then callback(i,4,'Lua Breakpoint')
 else local ok,err=pcall(phase83_step,i);if not ok then first_error={call=i,error=tostring(err)}end end
 if first_error then break end
end
if callback then callback:free()end
local result=phase83_finish()
assert(not first_error,'synthetic stream failed: '..tostring(first_error and first_error.error))
print(result)
