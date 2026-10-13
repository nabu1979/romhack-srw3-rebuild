if not __debug__:
    raise SystemExit('This verification/build helper must not run with Python optimization enabled')
from pathlib import Path
import hashlib,json,subprocess
root=Path(__file__).resolve().parent
original=json.loads((root/'source-provenance/upstream-tracked-sha256.json').read_text())
modified=json.loads((root/'source-provenance/getter-source-tracked-sha256.json').read_text())
u={x['path']:x['sha256'] for x in original};g={x['path']:x['sha256'] for x in modified}
changed=sorted(k for k in u.keys()|g.keys() if u.get(k)!=g.get(k));expected=['src/core/gpu.h','src/core/pcsxffi.lua','src/core/pcsxlua.cc'];assert changed==expected,changed
for name,table in [('upstream',u),('getter-source',g)]:
 for path,expected_hash in table.items():
  assert hashlib.sha256((root/name/path).read_bytes()).hexdigest()==expected_hash,(name,path)
base=(root/'upstream/src/core/gpu.h').read_text();mod=(root/'getter-source/src/core/gpu.h').read_text();getter='    // Unread FIFO bytes; observing the count does not consume GPU data.\n    size_t getReadFifoSize() { return m_readFifo->size(); }\n';assert mod.replace(getter,'')==base
base=(root/'upstream/src/core/pcsxlua.cc').read_text();mod=(root/'getter-source/src/core/pcsxlua.cc').read_text();a='uint64_t getGPUReadFifoSize() { return PCSX::g_emulator->m_gpu->getReadFifoSize(); }\n';b='    REGISTER(L, getGPUReadFifoSize);\n';assert mod.replace(a,'').replace(b,'')==base
base=(root/'upstream/src/core/pcsxffi.lua').read_text();mod=(root/'getter-source/src/core/pcsxffi.lua').read_text();a='uint64_t getGPUReadFifoSize();\n';b='        getReadFifoSize = function() return tonumber(C.getGPUReadFifoSize()) end,\n';assert mod.replace(a,'').replace(b,'')==base
fifo=(root/'upstream/src/support/file.h').read_text().split('class Fifo : public File {')[1];assert 'virtual size_t size() final override { return m_size; }' in fifo
pins=json.loads((root/'source-provenance/dependencies-pinned.json').read_text())
for name in ['upstream','getter-source']:
 for p in pins:
  if p['populated']: assert subprocess.check_output(['git','-C',str(root/name/p['path']),'rev-parse','HEAD'],text=True).strip()==p['sha']
protected=[]
for line in (root/'source-provenance/protected-inputs.sha256').read_text().splitlines():
 sha,path=line.split('  ',1);actual=hashlib.sha256((root/path).read_bytes()).hexdigest();assert actual==sha,path;protected.append({'path':path,'sha256':actual})
result={'status':'pass','scope':'source-only; runtime non-destruction and prehook behavior remain untested','commit':'9272f4405b38affe1cf0a866691f43e628cb4a99','source_file_count':len(u),'changed_files':changed,'insertions':6,'removals':0,'lua_api':'PCSX.GPU.getReadFifoSize()','lua_return':'number, unread bytes','ffi_signature':'uint64_t getGPUReadFifoSize()','cpp_signature':'size_t PCSX::GPU::getReadFifoSize()','getter_body':'return m_readFifo->size();','fifo_size_body':'return m_size;','populated_pinned_dependencies':sum(p['populated'] for p in pins),'protected_inputs':protected,'getter_patch_sha256':hashlib.sha256((root/'getter-only.patch').read_bytes()).hexdigest()}
(root/'source-contract.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
