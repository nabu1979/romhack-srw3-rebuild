#!/usr/bin/env python3
"""Verify or create additive private rifle copies. Never install/build/run game."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
PUBLIC=HERE.parent
PROFILE="player_first_rifle_nonlethal_fixture_v1"
PREPARERS={"sfc-owned-lethal-trial/prepare_lethal_source.py":"5435b4c1959a41745800a0c72ec0f506978833b68b19e5bd7d32bd417de53c59", "sfc-owned-trial/prepare_owned_source.py":"30ae0aeee6c09b35947c3c3c2da9e7db69e0cddaef0a50d8245f3a18ddd36059"}
ORIGINALS={"shard123":"15e36e2cf24eb88a4fe1092b91a3bf4df4205241373b42b82afb2c8452d3bb28", "boot_state":"df8b3e7511b481afee58c3fdf7e2e312337388d2988bba55a83aa3af7fcbd807", "savestate":"f2966b0a0dc3a41e9e9daf1727b6a2b87576c887ded814118f0d419c9efe21e8"}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(v,why):
    if not v:raise ValueError(why)
def reviewed():
    data={p:(PUBLIC/p).read_bytes() for p in PREPARERS}
    for p,b in data.items():require(sha(b)==PREPARERS[p],"Reviewed preparer identity: "+p)
    p=PUBLIC/"sfc-owned-lethal-trial/prepare_lethal_source.py"
    spec=importlib.util.spec_from_file_location("_rifle_reviewed",p);mod=importlib.util.module_from_spec(spec)
    previous=sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode=True
        exec(compile(data[str(p.relative_to(PUBLIC))],str(p),"exec"),mod.__dict__)
    finally:sys.dont_write_bytecode=previous
    require(all((PUBLIC/p).read_bytes()==b for p,b in data.items()),"Preparer changed during import")
    return mod
v4=reviewed();v1=v4.v1
BUILD_GUARD="""
/* Separate fixture-bound player-first rifle; original stores remain intact. */
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error SFC rifle trial requires static native dispatch without overlays/COSIM/PGXP
#endif
"""
HOOKS=("admit","evasion","barrier","publish","commit_enter","commit_finish","cleanup_scan_enter","cleanup_scan_finish","cleanup_pop_enter","cleanup_pop_finish","vm_decode_finish","producer_finish","original_decision")
SOURCES=(
 "sfc-gundam-rifle-runtime/runtime_bridge.cpp","sfc-gundam-rifle-runtime/runtime_reader.cpp",
 "sfc-gundam-rifle-runtime/source_proof.cpp","sfc-gundam-rifle-runtime/fixture_gate.cpp",
 "sfc-gundam-rifle-owner/gundam_rifle_owner.cpp",
 "sfc-gundam-rifle-arithmetic/gundam_rifle_arithmetic.cpp",
 "sfc-gundam-rifle-source/gundam_rifle_source.cpp",
 "sfc-one-sided-packet/one_sided_packet.cpp","sfc-owned-packet/sfc_owned_packet.cpp",
 "sfc-resolution-kernel/sfc_resolution_kernel.cpp","sfc-rng-wire/sfc_rng_wire.cpp",
 "sfc-prepared-input/sfc_prepared_input.cpp","sfc-core/sfc_core.cpp",
 "scene1-source-adapter/scene1_source_adapter.cpp","scene1-actor-mapping/scene1_actor_mapping.cpp",
 "sfc-growth-input/sfc_growth_input.cpp","sfc-mech-input/sfc_mech_input.cpp")
INCLUDES=("sfc-gundam-rifle-runtime","scene1-source-adapter","scene1-actor-mapping","sfc-growth-input","sfc-mech-input","sfc-prepared-input","sfc-core")
def additions():
    six=tuple(tuple(v4._lethal_addition(x) for x in group) for group in v4._original_additions())
    return {"shard122":(v4._cleanup_declarations(("cleanup_pop_enter","cleanup_pop_finish","vm_decode_finish")),"    (void)srw_sfc_lethal_cleanup_pop_enter(cpu);\n","    (void)srw_sfc_lethal_cleanup_pop_finish(cpu, _jt_80069F48);\n","    (void)srw_sfc_lethal_vm_decode_finish(cpu);\n"),
     "shard133":(v4._cleanup_declarations(("cleanup_scan_enter","cleanup_scan_finish")),"    (void)srw_sfc_lethal_cleanup_scan_enter(cpu);\n","    (void)srw_sfc_lethal_cleanup_scan_finish(cpu, _jt_8008C3C8);\n"),"shard136":six[0],"shard137":six[1]}
def rename(original,proposed,spans):
    require(not re.search(r"\bsrw_sfc_\w*",original),"Already patched input")
    restored=proposed
    for x in spans:
        require(restored.count(x)==1,"Ambiguous reviewed addition");restored=restored.replace(x,"",1)
    require(restored==original,"Reviewed splice changed original bytes")
    for x in spans:proposed=proposed.replace(x,x.replace(v4.BUILD_GUARD,BUILD_GUARD).replace("srw_sfc_lethal_","srw_sfc_rifle_"),1)
    return proposed

def add_checked(text,specs):
    original=text
    for anchor,addition,after in specs:text=v1.insert_at(text,anchor,addition,after,"rifle additive seam")
    restored=text
    for _,addition,_ in specs:
        require(restored.count(addition)==1,"Ambiguous new addition");restored=restored.replace(addition,"",1)
    require(restored==original,"New seam changed original bytes")
    require(v1.stores(original)==v1.stores(text),"Original instruction stores differ")
    return text

def patch_restores(boot,saves):
    require("srw_sfc_" not in boot+saves,"Already patched restore source")
    # buffer_begin occurs before all validity checks; applied sees the exact
    # accepted bytes while still owned by the ordinary loader, before free.
    decl="extern void srw_sfc_rifle_restore_buffer_begin(void);\nextern void srw_sfc_rifle_restore_buffer_applied(const uint8_t*, size_t, CPUState*);\n"
    signature="int boot_state_load_buffer(const uint8_t* file, size_t file_len,\n                           uint32_t bios_checksum, uint32_t entry_pc,\n                           CPUState* cpu) {\n"
    end="    return 1;\n}\n\nint boot_state_load(const char* path, uint32_t bios_checksum,"
    a=add_checked(boot,(("#include <zlib.h>\n",decl,True),(signature,"    srw_sfc_rifle_restore_buffer_begin();\n",True),(end,"    srw_sfc_rifle_restore_buffer_applied(file, file_len, cpu);\n",False)))
    decl="extern void srw_sfc_rifle_restore_request(void);\nextern void srw_sfc_rifle_restore_commit(CPUState*);\nextern void srw_sfc_rifle_restore_abort(void);\n"
    # The sole two-line failure anchor needs an insertion after its first line.
    fail="        if (!loaded) {\n            s_status_pending = 0;"
    require(saves.count(fail)==1,"Final restore failure anchor")
    b=saves.replace(fail,"        if (!loaded) {\n            srw_sfc_rifle_restore_abort();\n            s_status_pending = 0;",1)
    b=add_checked(b,(("#include \"psx_scheduler.h\"\n",decl,True),("    if (s_load_pending >= 0) {\n","        srw_sfc_rifle_restore_request();\n",True),("            psx_scheduler_resume_at(cpu->pc);\n","            srw_sfc_rifle_restore_commit(cpu);\n",False)))
    require(b.replace(decl,"",1).replace("        srw_sfc_rifle_restore_request();\n","",1).replace("            srw_sfc_rifle_restore_abort();\n","",1).replace("            srw_sfc_rifle_restore_commit(cpu);\n","",1)==saves,"Restore roundtrip")
    return a,b

def verify(boot,generated,runtime):
    boot,generated,runtime=map(Path,(boot,generated,runtime))
    paths={"boot":boot,"dispatch":generated/"SLPS_025.30_dispatch.c",**{f"shard{i}":generated/f"SLPS_025.30_full_{i}.c" for i in (122,123,133,136,137)},"boot_state":runtime/"boot_state.c","savestate":runtime/"savestate.c"}
    before={k:p.read_bytes() for k,p in paths.items()}
    for k,h in ORIGINALS.items():require(sha(before[k])==h,"Original identity: "+k)
    report,old=v4.verify(paths["boot"],paths["shard136"],paths["shard137"],paths["dispatch"],paths["shard122"],paths["shard133"])
    originals={k:b.decode("utf-8") for k,b in before.items() if k!="boot"}
    proposed={k:rename(originals[k],old[k],spans) for k,spans in additions().items()}
    for name,hook,ret in (("shard136","producer_finish","80094C68"),("shard123","original_decision","8006B7D0")):
        text=proposed.get(name,originals[name]);decl="extern int srw_sfc_rifle_"+hook+"(CPUState*, unsigned);\n"
        # Return instruction/delay slot and deferred-cycle flush precede this
        # anchor; normal interrupt check and return remain after the hook.
        proposed[name]=add_checked(text,((v1.INCLUDE,decl,True),(v4._return_anchor(ret),"    (void)srw_sfc_rifle_"+hook+"(cpu, _jt_"+ret+");\n",False)))
    expected=Counter({"srw_sfc_rifle_"+h:2 for h in HOOKS})
    require(Counter(re.findall(r"\bsrw_sfc_\w+","".join(proposed.values())))==expected,"Game hook set")
    proposed["boot_state"],proposed["savestate"]=patch_restores(originals["boot_state"],originals["savestate"])
    require(all(p.read_bytes()==before[k] for k,p in paths.items()),"Original changed during verification")
    reviewed_hash=sha(json.dumps(report,sort_keys=True,separators=(",",":")).encode())
    report=dict(profile=PROFILE,revision=3,verification_passed=True,scope="thirteen-site player-first rifle and actual successful restore receipt",reviewed_source_verification_sha256=reviewed_hash,input_sha256={k:sha(v) for k,v in before.items()},proposed_sha256={k:sha(v.encode()) for k,v in proposed.items()},runtime_connection_ready=False,game_execution=False,original_bytes_retained=True,originals_unchanged=True,host_sources=list(SOURCES),game_hooks=list(HOOKS),hook_prefix="srw_sfc_rifle_",semantic_sites=["8009426C","8009461C","80094D38","80095194","800957A8","80095DA4","8008C2D8","8008C3C8","80069F18","80069F48","80069D40","80094C68","8006B7D0"],restore_notifications=5,main_reset_connection_required=True)
    return report,proposed

def verify_components():
    path=HERE/"dependency_pins.json";obj=json.loads(path.read_text());pins=obj["files"]
    require(pins and all((PUBLIC/p).is_file() and sha((PUBLIC/p).read_bytes())==h for p,h in pins.items()),"Authored dependency pin mismatch")
    require(set(SOURCES).issubset(pins),"Unpinned component source")
    base={"files":{p:h for p,h in pins.items() if p!="sfc-gundam-rifle-runtime/contract_pins.hpp"},"originals":obj["originals"],"input_sha256":obj["input_sha256"]}
    canonical=json.dumps(base,sort_keys=True,separators=(",",":")).encode()
    expected={name:sha(name.encode()+b"\0"+canonical) for name in ("rules","native","cleanup")}
    require(obj["binding_sha256"]==expected,"Binding digest mismatch")
    header=(HERE/"contract_pins.hpp").read_text()
    for name,h in expected.items():require('const char* '+name+'="'+h+'";' in header,"Compiled binding mismatch")
    return sha(path.read_bytes())
def cmake():
    root=PUBLIC.resolve();require(not any(c in str(root) for c in '\n\r;"$\\'),"Unsupported CMake path")
    return "# Separate rifle trial only. Select all five game shards and both restore copies.\n# Parent must connect srw_sfc_rifle_reset at timeline resets. Do not combine owners.\ntarget_sources(psx-runtime PRIVATE\n"+"".join(f'  "{root/s}"\n' for s in SOURCES)+")\ntarget_include_directories(psx-runtime PRIVATE\n"+"".join(f'  "{root/s}"\n' for s in INCLUDES)+")\n"
def prepare(boot,generated,runtime,output):
    report,proposed=verify(boot,generated,runtime);report["dependency_manifest_sha256"]=verify_components()
    inputs=(Path(boot),Path(generated),Path(runtime))
    _,out=v1.private_destination(PUBLIC,Path(output),inputs)
    files={(("SLPS_025.30_full_"+k[5:]+".c") if k.startswith("shard") else k+".c"):v for k,v in proposed.items()}
    report.update(generated_source_written=True,private_game_derived_output=True)
    files.update({"rifle-trial.cmake":cmake(),"manifest.json":json.dumps(report,indent=2)+"\n"})
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    for name,value in files.items():
        with os.fdopen(os.open(out/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8",newline="") as f:f.write(value)
    require(all((out/n).read_bytes()==s.encode() for n,s in files.items()),"Output verification")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("boot","generated","runtime"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--output-dir",type=Path);args=p.parse_args()
    try:
        if args.output_dir:report=prepare(args.boot,args.generated,args.runtime,args.output_dir)
        else:report,_=verify(args.boot,args.generated,args.runtime)
        print(json.dumps(report,indent=2))
    except (ValueError,OSError,UnicodeError) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":main()
