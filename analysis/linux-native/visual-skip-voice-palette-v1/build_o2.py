#!/usr/bin/env python3
"""Build the isolated one-TU voice/palette companion; never run its executable.

Requires the pinned private voice-omit build, every inherited input, the existing
private/project/build graph, and host compiler/sysroot. This is a non-hermetic
incremental rebuild. Prepared sources stay under private/; a fresh, direct
/tmp/srw-voice-palette-* directory holds the output. Archiving is a separate step.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = ROOT / "private"
BASE = PRIVATE / "visual-skip-voice-omit-native-o2-v1"
NORMAL = PRIVATE / "project/build"
NINJA = ROOT / "sysroot/usr/bin/ninja"
BINARY = "SRW3_UI_Native_Prototype"
RUNTIME_SOURCE = "runtime/semantic_runtime.cpp"
PRIVATE_HEADER = "runtime/palette_choice_private.hpp"
ORIGINAL_RUNTIME_HEADERS = PRIVATE / "visual-skip-semantic-voice-prepared-v1/runtime"
EXPECTED_ASSET_HEADER = ORIGINAL_RUNTIME_HEADERS / "expected_asset_data.hpp"
EXPECTED_ASSET_SHA256 = "c76cbaa30b533067001111b1675a1de6d1968d8d08bd677bb8ca0ab56bdf0615"
OUTPUTS = {RUNTIME_SOURCE, PRIVATE_HEADER}
RESOURCE_DIRS = ("assets", "bios", "mods", "psx_execution")
RESOURCE_FILES = ("game.toml", "input.ini", BINARY + ".execution.json")
PINS = {
    BINARY: "a16caebbb4ebfc7b4a7e5307d91c020b4b3ea7af355ffcfbdf077be58ddcce7e",
    "build-plan.json": "8efd080919351736155610cdb8994017a253ba97686fa2b3f622d15b43456f5e",
    "object-map.json": "2de74077d389e89761fda31dcbc99ae7c929f2815b0d8a35dfe3c5c7144ddf1d",
}
LIMITATIONS = [
    "Requires the pinned private voice-omit base and all 469 original objects; only semantic_runtime.cpp is rebuilt, and shard 158 is reused unchanged.",
    "Requires the existing private/project/build graph, generated headers, private runtime headers, and sysroot; this script does not run Ninja build rules.",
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
            and re.fullmatch(r"srw-voice-palette-[A-Za-z0-9][A-Za-z0-9_.-]*", path.name)
            and path == path.resolve(),
            "output must be a canonical direct /tmp/srw-voice-palette-* path")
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
            require(path == prepared / "runtime", "unexpected prepared directory: " + str(path))
    require(actual == OUTPUTS | {"manifest.json"},
            "prepared inventory must contain only manifest.json and the two runtime outputs")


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True, type=Path,
                        help="fresh prepared private/ directory with srw-voice-palette-source-v1 manifest")
    parser.add_argument("--output", required=True, type=Path,
                        help="nonexistent direct /tmp/srw-voice-palette-* directory")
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
    require(old["schema"] == "srw-voice-omit-o2-v1"
            and old["working_directory"] == str(NORMAL), "pinned voice-omit build plan required")
    require(len(objects) == 469 and len({row["object"] for row in objects}) == 469,
            "expected 469 unique base objects")
    require(manifest["schema"] == "srw-voice-palette-source-v1", "prepared source schema")
    require(isinstance(manifest["outputs"], dict) and set(manifest["outputs"]) == OUTPUTS,
            "exactly semantic_runtime.cpp and the private palette data header are required")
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
    for row in objects:
        protect(protected, row["object"], row["object_sha256"])
        protect(protected, row["source"], row["source_sha256"])
    for path in (NORMAL / BINARY, NINJA, NORMAL / "build.ninja", NORMAL / "CMakeFiles/rules.ninja"):
        protect(protected, path, protected.get(str(path)))
    resources = resource_hashes(BASE)
    require(resources == old["resources"], "pinned base resource inventory differs")
    for name, expected in resources.items():
        protect(protected, BASE / name, expected)
    verify(protected)

    runtime_rows = [row for row in objects if Path(row["source"]).name == "semantic_runtime.cpp"]
    shard_rows = [row for row in objects if Path(row["source"]).name == "SLPS_025.30_full_158.c"]
    require(len(runtime_rows) == len(shard_rows) == 1, "unique runtime and shard 158 objects required")
    runtime_row, shard_row = runtime_rows[0], shard_rows[0]
    require(runtime_row["object"] == str(BASE / "objects/semantic_runtime.o")
            and shard_row["object"] == str(BASE / "objects/SLPS_025.30_full_158.c.o"),
            "voice-omit runtime and shard 158 objects must be retained as the immediate base")
    shard_identity = {key: shard_row[key] for key in ("source", "source_sha256", "object", "object_sha256")}
    templates = [command for command in old["compile_commands"]
                 if source_arg(command) == runtime_row["source"]]
    require(len(old["compile_commands"]) == 2 and len(templates) == 1,
            "pinned two-TU voice-omit runtime command template required")
    template = templates[0]
    check_flags(template)
    old_runtime = Path(runtime_row["source"]).parent
    require(old["runtime_headers"] == str(ORIGINAL_RUNTIME_HEADERS),
            "the original voice runtime header directory is required")
    require(not any(flag.startswith("-I") and "palette-prepared" in flag for flag in template),
            "inherited palette-prepared includes are forbidden")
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
    require(restored_runtime == template, "inherited compile flags or include order changed")
    source_text = (prepared / RUNTIME_SOURCE).read_text()
    require(source_text.count('#include "expected_asset_data.hpp"') == 1
            and source_text.count('#include "palette_choice_private.hpp"') == 1,
            "the rebuilt runtime must include the original asset data and private palette data once")
    quote_search = [prepared / "runtime"] + [Path(flag[2:]) for flag in runtime
                                             if flag.startswith("-I") and len(flag) > 2]
    asset_candidates = [(folder / "expected_asset_data.hpp").resolve()
                        for folder in quote_search if (folder / "expected_asset_data.hpp").is_file()]
    require(asset_candidates and asset_candidates[0] == EXPECTED_ASSET_HEADER.resolve(),
            "expected_asset_data.hpp must resolve to the original voice-prepared runtime header")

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
    target = runtime[runtime.index("-o") + 1]
    require(link.count(runtime_row["object"]) == 1, "one runtime link replacement required")
    link[link.index(runtime_row["object"])] = target
    runtime_row.update(old_source=runtime_row["source"], old_object=runtime_row["object"],
                       old_object_sha256=runtime_row["object_sha256"], source=source_arg(runtime),
                       object=target, action="replace")
    link[link.index("-o") + 1] = str(out / BINARY)
    # Preserve any inherited dependency-file option while isolating its output.
    link = ["-Wl,--dependency-file=" + str(out / "link.d")
            if x.startswith("-Wl,--dependency-file=") else x for x in link]
    require(len(link_objects(link)) == 469
            and set(link_objects(link)) == {row["object"] for row in objects},
            "replacement object map/link mismatch")
    require(shard_row["action"] == "reuse"
            and all(shard_row[key] == value for key, value in shard_identity.items()),
            "voice-omit shard 158 must be reused unchanged")
    for command in (runtime, link):
        protect(protected, Path(command[0]), protected.get(command[0]))
    for argument in old["link_command"][1:]:
        if not argument.startswith("-") and (argument.endswith(".a") or ".so" in Path(argument).name):
            path = Path(argument)
            path = path if path.is_absolute() else NORMAL / path
            protect(protected, path, protected.get(str(path)))
    require(not any(out == Path(path) or out in Path(path).parents for path in protected),
            "output must not contain protected inputs")
    verify(protected)

    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = str(ROOT / "sysroot/usr/lib/x86_64-linux-gnu")
    out.mkdir(mode=0o700)
    (out / "objects").mkdir()
    plan = {
        "schema": "srw-voice-palette-o2-v1", "protected_inputs": protected,
        "compile_commands": [runtime], "link_command": link, "working_directory": str(NORMAL),
        "base_binary_sha256": PINS[BINARY], "base_build_plan_sha256": PINS["build-plan.json"],
        "base_object_map_sha256": PINS["object-map.json"],
        "prepared_manifest_sha256": sha(prepared / "manifest.json"),
        "compile_count": 1, "replace_count": 1, "reuse_count": 468, "link_count": 469,
        "optimization": "O2", "inherited_compile_flags_unchanged": True,
        "inherited_include_order_unchanged": True, "headers_unchanged": True,
        "private_data_header_added": PRIVATE_HEADER, "private_header_same_translation_unit": True,
        "expected_asset_header": str(EXPECTED_ASSET_HEADER),
        "expected_asset_header_sha256": EXPECTED_ASSET_SHA256,
        "original_asset_header_resolution_verified": True,
        "modified_source_shards": [], "reused_voice_omit_shard_158": shard_identity,
        "runtime_headers": old["runtime_headers"], "resources": resources,
        "output_location": "fresh temporary directory", "runtime_executed": False,
        "hermetic_build": False, "dependency_limitations": LIMITATIONS,
    }
    build_error = None
    try:
        write_json(out / "build-plan.json", plan)
        with (out / "compile-0.log").open("w") as log:
            subprocess.run(runtime, cwd=NORMAL, env=env, stdout=log,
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
        require(sum(row["action"] == "replace" for row in objects) == 1
                and sum(row["action"] == "reuse" for row in objects) == 468,
                "exactly one replacement and 468 reused objects required")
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
            "schema": "srw-voice-palette-protected-validation-v1",
            "protected_inputs": len(protected), "protected_inputs_unchanged": not errors,
            "original_resources_unchanged": not resource_errors,
            "prepared_inventory_unchanged": not prepared_errors,
            "errors": errors + resource_errors + prepared_errors,
        })
        if build_error or errors or resource_errors or prepared_errors:
            write_json(out / "build-validation.json", {
                "schema": "srw-voice-palette-build-validation-v1", "success": False,
                "build_error": build_error, "preservation_errors": errors + resource_errors + prepared_errors,
                "protected_inputs": len(protected), "protected_inputs_unchanged": not errors,
                "runtime_executed": False, "hermetic_build": False,
                "dependency_limitations": LIMITATIONS,
            })
        require(not (errors or resource_errors or prepared_errors),
                "post-build preservation failed; inspect protected-validation.json")
    result = {
        "schema": "srw-voice-palette-build-validation-v1", "success": True,
        "binary_sha256": sha(out / BINARY), "compiled": 1, "replaced": 1,
        "reused": 468, "linked": 469, "O2": True,
        "inherited_compile_flags_unchanged": True, "inherited_include_order_unchanged": True,
        "headers_unchanged": True, "private_data_header_added": PRIVATE_HEADER,
        "private_header_sha256": sha(prepared / PRIVATE_HEADER),
        "private_header_same_translation_unit": True, "voice_omit_shard_158_reused_unchanged": True,
        "expected_asset_header": str(EXPECTED_ASSET_HEADER),
        "expected_asset_header_sha256": EXPECTED_ASSET_SHA256,
        "original_asset_header_resolution_verified": True,
        "protected_inputs": len(protected), "protected_inputs_unchanged": True,
        "original_binary_unchanged": True, "original_objects_unchanged": True,
        "original_sources_unchanged": True, "original_resources_unchanged": True,
        "copied_resources_verified": True, "prepared_inventory_unchanged": True,
        "runtime_executed": False, "hermetic_build": False, "dependency_limitations": LIMITATIONS,
        "build_plan_sha256": sha(out / "build-plan.json"),
        "object_map_sha256": sha(out / "object-map.json"),
        "protected_validation_sha256": sha(out / "protected-validation.json"),
        "compile_log_sha256": sha(out / "compile-0.log"), "link_log_sha256": sha(out / "link.log"),
    }
    write_json(out / "build-validation.json", result)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
