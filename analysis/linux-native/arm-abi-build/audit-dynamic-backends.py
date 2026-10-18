#!/usr/bin/env python3
"""Static audit of selected SDL dlopen candidates, not runtime/device validation."""
from pathlib import Path
import importlib.util,json,re
base=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('abi',base/'public/arm-abi-plan/audit_version_requirements.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
root=base/'private/bullseye-target-root'
config=(base/'private/bullseye-sdl-build/include-config-release/SDL2/SDL_config.h').read_text()
sonames=sorted(set(re.findall(r'^#define \w+ "(lib[^\"]+\.so[^\"]*)"',config,re.M)) | {'libEGL.so.1','libGLESv2.so.2','libGLESv1_CM.so.1','libGL.so.1','libdbus-1.so.3'})
reports={};unresolved=[];nodes={}
for name in sonames:
 path=next((root/d/name for d in ('usr/lib/aarch64-linux-gnu','lib/aarch64-linux-gnu') if (root/d/name).is_file()),None)
 if not path: unresolved.append(name);continue
 r=mod.audit(path.resolve(),root,base);reports[name]={'root_object':r['executable'],'closure_count':len(r['closure']),'closure_numeric_version_floor':r['closure_numeric_version_floor'],'unresolved':r['unresolved'],'missing_provider_version_definitions':r['missing_provider_version_definitions'],'static_version_node_check_passed':r['static_version_node_check_passed']};nodes.update(r['closure']);nodes[name]=r['executable']
versions=[v for obj in nodes.values() for vs in obj['version_needs_by_provider'].values() for v in vs]
out={'scope':'Selected SDL dynamic backend libraries from the isolated sysroot, plus their DT_NEEDED closure; static ELF metadata only. No driver/plugin discovery or hardware validation.','roots':sonames,'root_reports':reports,'unique_objects':nodes,'unresolved_roots':unresolved,'combined_numeric_version_floor':mod.numeric_floors(versions),'static_version_node_check_passed':not unresolved and all(r['static_version_node_check_passed'] for r in reports.values()),'limitations':['Actual handheld libraries may differ.','GPU vendor drivers, Mesa DRI modules, ALSA plugins, NSS and other dlopen dependencies are not exhaustively modeled.','No target CPU/kernel/graphics/audio/input/performance compatibility claim.']}
p=base/'public/arm-abi-build/sdl-dynamic-backends-abi.json';p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k] for k in ('roots','unresolved_roots','combined_numeric_version_floor','static_version_node_check_passed')},indent=2))
