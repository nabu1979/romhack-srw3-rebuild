#!/usr/bin/env python3
"""Pure byte-coverage/differential check; no emulation or external output data."""
from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,re,subprocess,os
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def req(v,m):
 if not v:raise ValueError(m)
def integer(s):
 t=ast.parse(s,mode='eval').body
 def run(n):
  if isinstance(n,ast.Constant) and type(n.value)==int:return n.value
  if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub)):return run(n.left)+(1 if isinstance(n.op,ast.Add) else -1)*run(n.right)
  raise ValueError('nonliteral range expression')
 return run(t)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();prep=a.prepared.resolve();out=a.output.absolute()
 req(ROOT/'private' in out.parents and not out.exists(),'fresh private test output');out.mkdir()
 spec=importlib.util.spec_from_file_location('sdk_source_verifier',HERE/'verify_sdk_patch.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);patches=v.verify(ROOT)
 source=(HERE/'semantic_runtime.cpp').read_text();body=re.search(r'constexpr unsigned sdk_original\[\]=\{([^}]+)\};',source).group(1)
 values=[integer(x.strip()) for x in body.split(',')];req(len(values)==8,'four reference intervals')
 cover=bytearray(0x1c304)
 for address,size in list(zip(values[::2],values[1::2]))+[(a-0x80000000,len(b)) for a,b in patches]:
  req(address>=0xf0000 and address+size<=0x10c304 and size>0,'bounded SDK interval')
  for i in range(address-0xf0000,address+size-0xf0000):cover[i]+=1
 req(all(n==1 for n in cover),'every SDK byte covered exactly once')
 code='#include "expected_metadata.hpp"\n#include <array>\n#include <cstdio>\n#include <cstring>\nint main(){std::array<unsigned char,0x200000> ram{};\n'
 for i,(address,data) in enumerate(patches):code+='std::memcpy(ram.data()+%du,semantic_metadata::sdk%d,%du);\n'%(address-0x80000000,i,len(data))
 code+='if(semantic_metadata::sdk_patches_match(nullptr)||!semantic_metadata::sdk_patches_match(ram.data()))return 1;\n'
 for address,data in patches:code+='for(unsigned i=%du;i<%du;++i){ram[i]^=1;if(semantic_metadata::sdk_patches_match(ram.data()))return 2;ram[i]^=1;if(!semantic_metadata::sdk_patches_match(ram.data()))return 3;}\n'%(address-0x80000000,address-0x80000000+len(data))
 code+='std::puts("PASS exact compatibility slices, null refusal and each-byte mutations");}\n'
 (out/'test.cpp').write_text(code)
 modes=[]
 for mode,flags in [('O2',['-O2']),('ubsan',['-O1','-fsanitize=undefined','-fno-sanitize-recover=all']),('asan',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
  exe=out/mode;subprocess.run(['g++','-std=c++17',*flags,'-I'+str(prep/'runtime'),str(out/'test.cpp'),'-o',str(exe)],check=True);subprocess.run([str(exe)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'},check=True);modes.append(mode)
 result={'schema':'srw-semantic-sdk-identity-tests-v1','original_reference_intervals':4,'exact_source_derived_slices':3,'every_sdk_byte_covered_exactly_once':True,'saved_fixture_is_static_comparison_only':True,'runtime_guest_execution':False,'modes':modes,'source_sha256':hashlib.sha256((HERE/'semantic_runtime.cpp').read_bytes()).hexdigest(),'expected_header_sha256':hashlib.sha256((prep/'runtime/expected_metadata.hpp').read_bytes()).hexdigest()}
 (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
