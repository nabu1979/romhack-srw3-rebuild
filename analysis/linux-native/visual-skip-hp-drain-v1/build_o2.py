#!/usr/bin/env python3
"""Build the isolated two-TU HP-drain companion; never run its executable.

Requires the frozen temporary voice/palette build, all inherited inputs, the existing
private/project/build graph, and host compiler/sysroot. This is a non-hermetic
incremental rebuild. Prepared sources stay under private/; a fresh, direct
/tmp/srw-hp-drain-* directory holds the output. Archiving is a separate step.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = ROOT / "private"
BASE = Path("/tmp/srw-voice-palette-native-o2-v1")
NORMAL = PRIVATE / "project/build"
NINJA = ROOT / "sysroot/usr/bin/ninja"
BINARY = "SRW3_UI_Native_Prototype"
RUNTIME_SOURCE = "runtime/semantic_runtime.cpp"
GAME_SOURCE = "game/SLPS_025.30_full_156.c"
PRIVATE_HEADER = "runtime/drain_core.hpp"
ORIGINAL_GAME_SOURCE = PRIVATE / "project/generated" / Path(GAME_SOURCE).name
ORIGINAL_GAME_OBJECT = PRIVATE / "visual-game-native-v6-o2/objects/231.o"
ORIGINAL_GAME_HEADER = ORIGINAL_GAME_SOURCE.parent / "SLPS_025.30_decls.h"
ORIGINAL_GAME_HEADER_SHA256 = "029145ff6255344372dc8435f9dfe3247ee67d042d8f316ca84322f11f3a62cc"
PALETTE_HEADER = PRIVATE / "visual-skip-voice-palette-prepared-v1/runtime/palette_choice_private.hpp"
PALETTE_SHA256 = "1c9a06f9c35b2547bfd3b88ac162129f854d1d0034828a5caf7903df5422cfc8"
ORIGINAL_RUNTIME_HEADERS = PRIVATE / "visual-skip-semantic-voice-prepared-v1/runtime"
EXPECTED_ASSET_HEADER = ORIGINAL_RUNTIME_HEADERS / "expected_asset_data.hpp"
EXPECTED_ASSET_SHA256 = "c76cbaa30b533067001111b1675a1de6d1968d8d08bd677bb8ca0ab56bdf0615"
OUTPUTS = {RUNTIME_SOURCE, GAME_SOURCE, PRIVATE_HEADER}
RESOURCE_DIRS = ("assets", "bios", "mods", "psx_execution")
RESOURCE_FILES = ("game.toml", "input.ini", BINARY + ".execution.json")
PINS = {
    BINARY: "f532c37f9292f3342431de3e6b638f38f4c36c9e5d3536881f6d32c5c08a1494",
    "build-plan.json": "44bc56ace0db0f952b95206c1fe1fa1029d7194915290ebb7d883a500915cc6e",
    "object-map.json": "f8ddd6517a40be107857d3980f4e0bead96dd4a4f24527e5d5457a1fc562b384",
}
LIMITATIONS = [
    "Requires the pinned frozen voice/palette base and all 469 original objects; only semantic_runtime.cpp and shard 156 are rebuilt; shard 158 is reused unchanged.",
    "Requires the existing private/project/build graph, generated headers, private runtime headers, and sysroot; Ninja is used only to read its compilation database, never to run build rules.",
    "Direct compiler/Ninja programs and explicit link files are hash-checked before and after the build; compiler subprograms, implicit system headers, startup objects, and implicitly resolved libraries are not exhaustively pinned.",
    "The inherited link command uses host shared libraries, -ldl, and the existing sysroot rpath; transitive runtime dependencies are not bundled or exhaustively validated.",
    "Build validation establishes hashes and object replacement only; it does not execute the binary or establish behavioral correctness.",
    "The temporary output refers to protected private sources and reused objects by absolute path; archival and full hash verification are the caller's responsibility.",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n")


def protect(protected, path, expected=None):
    path = Path(path)
    require(path.is_absolute() and path.is_file(), "missing/relative input: " + str(path))
    expected = sha(path) if expected is None else expected
    require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected),
            "invalid SHA-256: " + str(path))
    key = str(path)
    require(key not in protected or protected[key] == expected,
            "conflicting input identities: " + key)
    protected[key] = expected


def preservation_errors(protected):
    errors = []
    for path, expected in protected.items():
        try:
            if sha(path) != expected:
                errors.append("protected input changed: " + path)
        except OSError as error:
            errors.append("protected input unavailable: %s: %s" % (path, error))
    return errors


def verify(protected):
    errors = preservation_errors(protected)
    require(not errors, "\n".join(errors))


def private_path(path):
    path = path.absolute()
    require(path == path.resolve() and PRIVATE in path.parents,
            "canonical path below private/ required: " + str(path))
    return path


def output_path(path):
    require(path.is_absolute() and path.parent == Path("/tmp")
            and re.fullmatch(r"srw-hp-drain-[A-Za-z0-9][A-Za-z0-9_.-]*", path.name)
            and path == path.resolve(),
            "output must be a canonical direct /tmp/srw-hp-drain-* path")
    require(not path.exists() and not path.is_symlink(),
            "fresh isolated output directory required: " + str(path))
    return path


def check_prepared(prepared):
    require(prepared.is_dir(), "prepared directory missing")
    actual = set()
    for path in prepared.rglob("*"):
        require(not path.is_symlink(), "prepared symlink unsupported: " + str(path))
        require(path.is_dir() or path.is_file(), "unsupported prepared entry: " + str(path))
        if path.is_file():
            actual.add(str(path.relative_to(prepared)))
        else:
            require(path in (prepared / "runtime", prepared / "game"),
                    "unexpected prepared directory: " + str(path))
    require(actual == OUTPUTS | {"manifest.json"},
            "prepared inventory must contain only manifest.json, two sources, and drain_core.hpp")


def source_arg(command):
    require(command.count("-c") == 1 and command.count("-o") == 1,
            "expected one source and output in compile command")
    require(command.index("-c") + 1 < len(command)
            and command.index("-o") + 1 < len(command), "missing compile path operand")
    return command[command.index("-c") + 1]


def check_flags(command):
    require([x for x in command if x.startswith("-O")] == ["-O2"],
            "exactly one -O2 optimization flag required")
    require(not any(x.startswith(("-flto", "-ffast-math", "-funsafe-math"))
                    for x in command), "LTO/fast-math flags are forbidden")
    require("-ffp-contract=off" in command, "preserve floating-point contraction setting")


def resource_hashes(directory):
    result = {}
    for name in RESOURCE_DIRS:
        root = directory / name
        require(root.is_dir() and not root.is_symlink(), "resource directory required: " + str(root))
        for path in sorted(root.rglob("*")):
            require(not path.is_symlink(), "resource symlink unsupported: " + str(path))
            require(path.is_dir() or path.is_file(), "unsupported resource entry: " + str(path))
            if path.is_file():
                result[str(path.relative_to(directory))] = sha(path)
    for name in RESOURCE_FILES:
        require(not (directory / name).is_symlink(), "resource symlink unsupported: " + name)
        result[name] = sha(directory / name)
    return result


def link_objects(command):
    return [argument for argument in command if argument.endswith(".o")]


def shard_command(template, includes, source, obj):
    """Preserve graph options/order, replacing only source/output/deps and O2.

    Keep debug flags as in the original v6 O2 recipe. No Ninja build rule runs.
    The existing C compilation database is Debug-configured, so its dependency
    output options are removed and a single -O2 is appended explicitly.
    """
    source_arg(template)
    command = [template[0]] + ["-I" + str(path) for path in includes]
    index = 1
    while index < len(template):
        flag = template[index]
        if flag in ("-o", "-c", "-MF", "-MT", "-MQ"):
            require(index + 1 < len(template), "missing flag operand: " + flag)
            index += 2
            continue
        if (flag in ("-M", "-MM", "-MD", "-MMD", "-MP", "-MG")
                or flag.startswith(("-O", "-MF", "-MT", "-MQ"))):
            index += 1
            continue
        command.append(flag)
        index += 1
    command.extend(["-O2", "-c", str(source), "-o", str(obj)])
    check_flags(command)
    return command


def check_quote_header(command, source, name, expected, protected):
    # These pinned commands use joined -I flags only. Reject an unmodelled
    # search mode instead of falsely claiming first-match header verification.
    require(not any(flag == "-I" or flag.startswith(("-iquote", "-isystem", "-idirafter", "-iprefix"))
                    for flag in command), "unsupported include search mode")
    search = [Path(source).parent] + [Path(flag[2:]) for flag in command
                                   if flag.startswith("-I") and len(flag) > 2]
    candidates = [(folder / name).resolve() for folder in search if (folder / name).is_file()]
    require(candidates and candidates[0] == expected.resolve(),
            name + " does not resolve to the required header: " + str(expected))
    require(str(expected) in protected, "resolved header must be hash protected: " + str(expected))


def build_environment():
    env = os.environ.copy()
    # Keep external compiler include/plugin/output overrides out of the frozen
    # commands. Dynamic libraries retain the established local sysroot setup.
    for name in ("CPATH", "C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH", "OBJC_INCLUDE_PATH",
                 "COMPILER_PATH", "GCC_EXEC_PREFIX", "LIBRARY_PATH", "DEPENDENCIES_OUTPUT",
                 "SUNPRO_DEPENDENCIES", "LD_PRELOAD", "LD_AUDIT"):
        env.pop(name, None)
    env["LD_LIBRARY_PATH"] = str(ROOT / "sysroot/usr/lib/x86_64-linux-gnu")
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True, type=Path,
                        help="prepared private/ directory with srw-hp-drain-prepare-v1 manifest")
    parser.add_argument("--output", required=True, type=Path,
                        help="nonexistent direct /tmp/srw-hp-drain-* directory")
    args = parser.parse_args()
    prepared, out = private_path(args.prepared), output_path(args.output)
    check_prepared(prepared)

    protected = {}
    for name, expected in PINS.items():
        protect(protected, BASE / name, expected)
    verify(protected)
    old = read_json(BASE / "build-plan.json")
    objects = read_json(BASE / "object-map.json")
    manifest = read_json(prepared / "manifest.json")
    require(old["schema"] == "srw-voice-palette-o2-v1"
            and old["working_directory"] == str(NORMAL), "pinned voice/palette build plan required")
    require(len(objects) == 469 and len({row["object"] for row in objects}) == 469,
            "expected 469 unique base objects")
    require(manifest["schema"] == "srw-hp-drain-prepare-v1", "prepared source schema")
    require(isinstance(manifest["outputs"], dict) and set(manifest["outputs"]) == OUTPUTS,
            "exactly semantic_runtime.cpp, shard 156, and drain_core.hpp are required")
    require(isinstance(old["protected_inputs"], dict) and len(old["protected_inputs"]) >= 1600,
            "all 1600+ inherited protected inputs are required")
    for inputs in (old["protected_inputs"], manifest["protected_inputs"]):
        require(isinstance(inputs, dict), "protected_inputs must be an absolute SHA-256 mapping")
        for path, expected in inputs.items():
            protect(protected, path, expected)
    protect(protected, prepared / "manifest.json")
    protect(protected, Path(__file__).resolve())
    for name, expected in manifest["outputs"].items():
        protect(protected, prepared / name, expected)
    protect(protected, EXPECTED_ASSET_HEADER, EXPECTED_ASSET_SHA256)
    protect(protected, PALETTE_HEADER, PALETTE_SHA256)
    protect(protected, ORIGINAL_GAME_HEADER, ORIGINAL_GAME_HEADER_SHA256)
    for row in objects:
        protect(protected, row["object"], row["object_sha256"])
        protect(protected, row["source"], row["source_sha256"])
    for path in (NORMAL / BINARY, NINJA, NORMAL / "build.ninja", NORMAL / "CMakeFiles/rules.ninja"):
        protect(protected, path, protected.get(str(path)))
    resources = resource_hashes(BASE)
    require(resources == old["resources"], "pinned base resource inventory differs")
    for name, expected in resources.items():
        protect(protected, BASE / name, expected)
    # The command defines this original profile's absolute path, so checking
    # only the frozen resource copy would not protect the actual compiler input.
    profile = "psx_execution/psx-runtime/profile.h"
    protect(protected, NORMAL / profile, resources[profile])
    verify(protected)

    runtime_rows = [row for row in objects if Path(row["source"]).name == "semantic_runtime.cpp"]
    game_rows = [row for row in objects if Path(row["source"]).name == Path(GAME_SOURCE).name]
    voice_rows = [row for row in objects if Path(row["source"]).name == "SLPS_025.30_full_158.c"]
    require(len(runtime_rows) == len(game_rows) == len(voice_rows) == 1,
            "unique runtime, shard 156, and preserved shard 158 objects required")
    runtime_row, game_row, voice_row = runtime_rows[0], game_rows[0], voice_rows[0]
    require(runtime_row["object"] == str(BASE / "objects/semantic_runtime.o")
            and Path(runtime_row["source"]).parent == PALETTE_HEADER.parent,
            "frozen voice/palette runtime object and source are required")
    require(game_row["source"] == str(ORIGINAL_GAME_SOURCE)
            and game_row["object"] == str(ORIGINAL_GAME_OBJECT),
            "shard 156 must be the unchanged original generated source and original object 231.o")
    voice_identity = {key: voice_row[key] for key in ("source", "source_sha256", "object", "object_sha256")}
    require(voice_identity == old["reused_voice_omit_shard_158"],
            "voice-omit shard 158 identity differs from the pinned base")
    templates = [command for command in old["compile_commands"]
                 if source_arg(command) == runtime_row["source"]]
    require(len(old["compile_commands"]) == len(templates) == 1,
            "pinned one-TU voice/palette runtime command template required")
    template = templates[0]
    check_flags(template)
    old_runtime = Path(runtime_row["source"]).parent
    require(old["runtime_headers"] == str(ORIGINAL_RUNTIME_HEADERS),
            "the original voice runtime header directory is required")
    require(old["expected_asset_header"] == str(EXPECTED_ASSET_HEADER)
            and old["expected_asset_header_sha256"] == EXPECTED_ASSET_SHA256,
            "base original asset header identity differs")
    require("-I" + str(old_runtime) in template
            and "-I" + old["runtime_headers"] in template, "original runtime includes missing")
    runtime = list(template)
    runtime.insert(1, "-I" + str(prepared / "runtime"))
    runtime[runtime.index("-c") + 1] = str(prepared / RUNTIME_SOURCE)
    runtime[runtime.index("-o") + 1] = str(out / "objects/semantic_runtime.o")
    check_flags(runtime)
    restored_runtime = list(runtime)
    require(restored_runtime.pop(1) == "-I" + str(prepared / "runtime"), "new runtime include must be first")
    restored_runtime[restored_runtime.index("-c") + 1] = source_arg(template)
    restored_runtime[restored_runtime.index("-o") + 1] = template[template.index("-o") + 1]
    require(restored_runtime == template, "inherited runtime compile flags or include order changed")
    source_text = (prepared / RUNTIME_SOURCE).read_text()
    for name, path in (("expected_asset_data.hpp", EXPECTED_ASSET_HEADER),
                       ("palette_choice_private.hpp", PALETTE_HEADER),
                       ("drain_core.hpp", prepared / PRIVATE_HEADER)):
        require(source_text.count('#include "' + name + '"') == 1,
                "the rebuilt runtime must include " + name + " exactly once")
        check_quote_header(runtime, prepared / RUNTIME_SOURCE, name, path, protected)

    env = build_environment()
    # -t compdb reads the existing graph; it never invokes Ninja build rules.
    compdb = subprocess.check_output([str(NINJA), "-C", str(NORMAL), "-t", "compdb"],
                                     cwd=NORMAL, env=env, text=True)
    candidates = []
    for record in json.loads(compdb):
        command = shlex.split(record["command"])
        if "-c" in command and "-o" in command and Path(source_arg(command)).name == Path(GAME_SOURCE).name:
            candidates.append((record, command))
    require(len(candidates) == 1, "unique shard 156 Ninja compile command required")
    record, graph_template = candidates[0]
    require(Path(record["directory"]).resolve() == NORMAL.resolve(), "unexpected compile directory")
    original_source = Path(source_arg(graph_template))
    original_source = original_source if original_source.is_absolute() else NORMAL / original_source
    require(original_source.resolve() == ORIGINAL_GAME_SOURCE.resolve(), "unexpected original shard source")
    # Added source/runtime directories come first; the graph's existing include
    # flags remain intact and ordered. The private admission headers retain the
    # same precedence used by the earlier two-TU voice-omit build.
    includes = [prepared / "game", prepared / "runtime", ORIGINAL_GAME_SOURCE.parent,
                old_runtime, ORIGINAL_RUNTIME_HEADERS,
                PRIVATE / "psxrecomp-visual-wait-admission-v1/runtime/include"]
    shard = shard_command(graph_template, includes, prepared / GAME_SOURCE,
                          out / "objects/SLPS_025.30_full_156.c.o")
    original_includes = [flag for flag in graph_template if flag.startswith("-I")]
    require([flag for flag in shard if flag.startswith("-I")] ==
            ["-I" + str(path) for path in includes] + original_includes,
            "shard include prefix or inherited include order changed")
    check_quote_header(shard, prepared / GAME_SOURCE, "SLPS_025.30_decls.h",
                       ORIGINAL_GAME_HEADER, protected)
    jobs = [runtime, shard]

    link = list(old["link_command"])
    require(len(link_objects(link)) == 469
            and set(link_objects(link)) == {row["object"] for row in objects},
            "base object map/link must contain exactly the same 469 unique objects")
    require(link.count("-o") == 1 and link.index("-o") + 1 < len(link), "one link output required")
    require(link[link.index("-o") + 1] == str(BASE / BINARY), "unexpected base link output")
    require(not any(x.startswith(("-flto", "-ffast-math", "-funsafe-math")) for x in link),
            "unsafe link flags")
    for row in objects:
        row["action"] = "reuse"
    for row, command in zip((runtime_row, game_row), jobs):
        target = command[command.index("-o") + 1]
        require(link.count(row["object"]) == 1, "one link replacement required per rebuilt TU")
        link[link.index(row["object"])] = target
        row.update(old_source=row["source"], old_source_sha256=row["source_sha256"],
                   old_object=row["object"], old_object_sha256=row["object_sha256"],
                   source=source_arg(command), object=target, action="replace")
    link[link.index("-o") + 1] = str(out / BINARY)
    link = ["-Wl,--dependency-file=" + str(out / "link.d")
            if x.startswith("-Wl,--dependency-file=") else x for x in link]
    require(len(link_objects(link)) == 469
            and set(link_objects(link)) == {row["object"] for row in objects},
            "replacement object map/link mismatch")
    require(voice_row["action"] == "reuse"
            and all(voice_row[key] == value for key, value in voice_identity.items()),
            "voice-omit shard 158 must be reused unchanged")
    for command in jobs + [link]:
        protect(protected, Path(command[0]), protected.get(command[0]))
    for argument in old["link_command"][1:]:
        if not argument.startswith("-") and (argument.endswith(".a") or ".so" in Path(argument).name):
            path = Path(argument)
            path = path if path.is_absolute() else NORMAL / path
            protect(protected, path, protected.get(str(path)))
    require(not any(out == Path(path) or out in Path(path).parents for path in protected),
            "output must not contain protected inputs")
    verify(protected)

    out.mkdir(mode=0o700)
    (out / "objects").mkdir()
    plan = {
        "schema": "srw-hp-drain-o2-v1", "protected_inputs": protected,
        "compile_commands": jobs, "link_command": link, "working_directory": str(NORMAL),
        "base_binary_sha256": PINS[BINARY], "base_build_plan_sha256": PINS["build-plan.json"],
        "base_object_map_sha256": PINS["object-map.json"],
        "prepared_manifest_sha256": sha(prepared / "manifest.json"),
        "compile_count": 2, "replace_count": 2, "reuse_count": 467, "link_count": 469,
        "optimization": "O2", "inherited_runtime_compile_flags_unchanged": True,
        "shard_compile_normalization": "source/output/dependency flags replaced; single O2; debug and other graph options preserved",
        "inherited_include_order_unchanged": True, "headers_unchanged": True,
        "private_data_header_added": PRIVATE_HEADER, "private_header_same_translation_unit": True,
        "expected_asset_header": str(EXPECTED_ASSET_HEADER),
        "expected_asset_header_sha256": EXPECTED_ASSET_SHA256,
        "palette_header": str(PALETTE_HEADER), "palette_header_sha256": PALETTE_SHA256,
        "original_game_header": str(ORIGINAL_GAME_HEADER),
        "original_game_header_sha256": ORIGINAL_GAME_HEADER_SHA256,
        "original_asset_header_resolution_verified": True,
        "original_palette_header_resolution_verified": True,
        "new_drain_header_resolution_verified": True,
        "modified_source_shards": [Path(GAME_SOURCE).name], "reused_voice_omit_shard_158": voice_identity,
        "runtime_headers": old["runtime_headers"], "resources": resources,
        "output_location": "fresh temporary directory", "runtime_executed": False,
        "compiler_environment_overrides_removed": True,
        "hermetic_build": False, "dependency_limitations": LIMITATIONS,
    }
    build_error = None
    try:
        write_json(out / "shard-compile-template.json", record)
        write_json(out / "build-plan.json", plan)
        for index, command in enumerate(jobs):
            with (out / ("compile-%d.log" % index)).open("w") as log:
                subprocess.run(command, cwd=NORMAL, env=env, stdout=log,
                               stderr=subprocess.STDOUT, check=True)
        with (out / "link.log").open("w") as log:
            subprocess.run(link, cwd=NORMAL, env=env, stdout=log,
                           stderr=subprocess.STDOUT, check=True)
        for name in RESOURCE_DIRS:
            shutil.copytree(BASE / name, out / name)
        for name in RESOURCE_FILES:
            shutil.copy2(BASE / name, out / name)
        require(resource_hashes(out) == resources, "copied resource hashes differ")
        for row in objects:
            actual_object = sha(row["object"])
            actual_source = sha(row["source"])
            if row["action"] == "reuse":
                require(actual_object == row["object_sha256"]
                        and actual_source == row["source_sha256"], "reused input identity changed")
            row["object_sha256"] = actual_object
            row["source_sha256"] = actual_source
        require(sum(row["action"] == "replace" for row in objects) == 2
                and sum(row["action"] == "reuse" for row in objects) == 467,
                "exactly two replacements and 467 reused objects required")
        write_json(out / "object-map.json", objects)
    except BaseException as error:
        build_error = "%s: %s" % (type(error).__name__, error)
        raise
    finally:
        # Failed compiler/linker runs retain logs and partial output. Record the
        # complete preservation check even on failure; never label it success.
        errors = preservation_errors(protected)
        resource_errors = []
        try:
            require(resource_hashes(BASE) == resources, "original resource inventory changed")
        except (OSError, ValueError) as error:
            resource_errors.append(str(error))
        prepared_errors = []
        try:
            check_prepared(prepared)
        except (OSError, ValueError) as error:
            prepared_errors.append(str(error))
        write_json(out / "protected-validation.json", {
            "schema": "srw-hp-drain-protected-validation-v1",
            "protected_inputs": len(protected), "protected_inputs_unchanged": not errors,
            "original_resources_unchanged": not resource_errors,
            "prepared_inventory_unchanged": not prepared_errors,
            "errors": errors + resource_errors + prepared_errors,
        })
        if build_error or errors or resource_errors or prepared_errors:
            write_json(out / "build-validation.json", {
                "schema": "srw-hp-drain-build-validation-v1", "success": False,
                "build_error": build_error, "preservation_errors": errors + resource_errors + prepared_errors,
                "protected_inputs": len(protected), "protected_inputs_unchanged": not errors,
                "runtime_executed": False, "hermetic_build": False,
                "dependency_limitations": LIMITATIONS,
            })
        require(not (errors or resource_errors or prepared_errors),
                "post-build preservation failed; inspect protected-validation.json")
    result = {
        "schema": "srw-hp-drain-build-validation-v1", "success": True,
        "binary_sha256": sha(out / BINARY), "compiled": 2, "replaced": 2,
        "reused": 467, "linked": 469, "O2": True,
        "inherited_runtime_compile_flags_unchanged": True, "inherited_include_order_unchanged": True,
        "headers_unchanged": True, "private_data_header_added": PRIVATE_HEADER,
        "private_header_sha256": sha(prepared / PRIVATE_HEADER),
        "private_header_same_translation_unit": True, "voice_omit_shard_158_reused_unchanged": True,
        "expected_asset_header": str(EXPECTED_ASSET_HEADER),
        "expected_asset_header_sha256": EXPECTED_ASSET_SHA256,
        "palette_header": str(PALETTE_HEADER), "palette_header_sha256": PALETTE_SHA256,
        "original_game_header": str(ORIGINAL_GAME_HEADER),
        "original_game_header_sha256": ORIGINAL_GAME_HEADER_SHA256,
        "original_asset_header_resolution_verified": True,
        "original_palette_header_resolution_verified": True,
        "new_drain_header_resolution_verified": True,
        "protected_inputs": len(protected), "protected_inputs_unchanged": True,
        "original_binary_unchanged": True, "original_objects_unchanged": True,
        "original_sources_unchanged": True, "original_resources_unchanged": True,
        "copied_resources_verified": True, "prepared_inventory_unchanged": True,
        "runtime_executed": False, "hermetic_build": False, "dependency_limitations": LIMITATIONS,
        "build_plan_sha256": sha(out / "build-plan.json"),
        "object_map_sha256": sha(out / "object-map.json"),
        "protected_validation_sha256": sha(out / "protected-validation.json"),
        "shard_compile_template_sha256": sha(out / "shard-compile-template.json"),
        "compile_log_sha256": [sha(out / ("compile-%d.log" % index)) for index in range(2)],
        "link_log_sha256": sha(out / "link.log"),
    }
    write_json(out / "build-validation.json", result)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
