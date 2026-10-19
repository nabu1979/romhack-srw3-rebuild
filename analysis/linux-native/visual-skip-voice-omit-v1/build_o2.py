#!/usr/bin/env python3
"""Build the isolated, two-TU voice-omit companion; never run the executable.

Requires the pinned private voice build, all its inherited inputs, the configured
private/project/build Ninja graph, and the existing host compiler/sysroot. This
is an incremental local rebuild, not a standalone or hermetic toolchain recipe.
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
BASE = PRIVATE / "visual-skip-semantic-voice-native-o2-v1"
NORMAL = PRIVATE / "project/build"
NINJA = ROOT / "sysroot/usr/bin/ninja"
BINARY = "SRW3_UI_Native_Prototype"
RUNTIME_SOURCE = "runtime/semantic_runtime.cpp"
GAME_SOURCE = "game/SLPS_025.30_full_158.c"
OUTPUTS = {RUNTIME_SOURCE, GAME_SOURCE}
RESOURCE_DIRS = ("assets", "bios", "mods", "psx_execution")
RESOURCE_FILES = ("game.toml", "input.ini", BINARY + ".execution.json")
PINS = {
    BINARY: "098341973ed5a702039f0f35f56fe017516cb7fbdc4a388c8cbe837984258aa2",
    "build-plan.json": "bef7bf23b94acc01e5ac046d3afbeacf6310e4a0f0afb6b921676f50e7eef918",
    "object-map.json": "fa8eb86f945093989fb682a57f6cbf2c799a58e76ce696cd468de06627d56633",
}
LIMITATIONS = [
    "Requires the pinned private base and all 469 original objects; only two translation units are rebuilt.",
    "Requires the existing private/project/build Ninja graph, generated headers, private runtime headers, and sysroot.",
    "Direct compiler/Ninja programs and explicit link files are hash-checked before and after the build; compiler subprograms, implicit system headers, startup objects, and implicitly resolved libraries are not exhaustively pinned.",
    "The inherited link command uses host shared libraries, -ldl, and the existing sysroot rpath; transitive runtime dependencies are not bundled or exhaustively validated.",
    "Build validation establishes hashes and object replacement only; it does not execute the binary or establish behavioral correctness.",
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


def verify(protected):
    for path, expected in protected.items():
        require(sha(path) == expected, "protected input changed: " + path)


def private_path(path):
    path = path.absolute()
    require(path == path.resolve() and PRIVATE in path.parents,
            "canonical path below private/ required: " + str(path))
    return path


def source_arg(command):
    require(command.count("-c") == 1 and command.count("-o") == 1,
            "expected one source and output in compile command")
    return command[command.index("-c") + 1]


def check_flags(command):
    require([x for x in command if x.startswith("-O")] == ["-O2"],
            "exactly one -O2 optimization flag required")
    require(not any(x.startswith(("-flto", "-ffast-math", "-funsafe-math"))
                    for x in command), "LTO/fast-math flags are forbidden")
    require("-ffp-contract=off" in command, "preserve floating-point contraction setting")


def shard_command(template, includes, source, obj):
    """Keep the original C command except paths, O/debug/dependency flags."""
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
                or flag.startswith(("-O", "-g", "-MF", "-MT", "-MQ"))):
            index += 1
            continue
        command.append(flag)
        index += 1
    command.extend(["-O2", "-c", str(source), "-o", str(obj)])
    check_flags(command)
    return command


def resource_hashes(directory):
    result = {}
    for name in RESOURCE_DIRS:
        root = directory / name
        require(root.is_dir() and not root.is_symlink(), "resource directory required: " + str(root))
        for path in sorted(root.rglob("*")):
            require(not path.is_symlink(), "resource symlink unsupported: " + str(path))
            if path.is_file():
                result[str(path.relative_to(directory))] = sha(path)
    for name in RESOURCE_FILES:
        require(not (directory / name).is_symlink(), "resource symlink unsupported: " + name)
        result[name] = sha(directory / name)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    prepared, out = private_path(args.prepared), private_path(args.output)
    require(prepared.is_dir(), "prepared directory missing")
    require(not out.exists() and not out.is_symlink() and prepared != out
            and prepared not in out.parents and out not in prepared.parents,
            "fresh isolated output directory required")

    protected = {}
    for name, expected in PINS.items():
        protect(protected, BASE / name, expected)
    verify(protected)
    old = read_json(BASE / "build-plan.json")
    objects = read_json(BASE / "object-map.json")
    manifest = read_json(prepared / "manifest.json")
    require(len(objects) == 469 and len({row["object"] for row in objects}) == 469,
            "expected 469 unique base objects")
    require(manifest["schema"] == "srw-voice-omit-source-v1", "prepared source schema")
    require(set(manifest["outputs"]) == OUTPUTS, "exactly the two prepared sources are required")
    for folder in ("runtime", "game"):
        actual = {str(p.relative_to(prepared)) for p in (prepared / folder).rglob("*") if p.is_file()}
        require(actual == {name for name in OUTPUTS if name.startswith(folder + "/")},
                "prepared directories must not shadow unchanged base headers")
    for inputs in (old["protected_inputs"], manifest["protected_inputs"]):
        require(isinstance(inputs, dict), "protected_inputs must be a SHA-256 mapping")
        for path, expected in inputs.items():
            protect(protected, path, expected)
    protect(protected, prepared / "manifest.json")
    protect(protected, Path(__file__).resolve())
    for name, expected in manifest["outputs"].items():
        path = prepared / name
        require(path == path.resolve(), "prepared sources must not be symlinks")
        protect(protected, path, expected)
    for row in objects:
        protect(protected, row["object"], row["object_sha256"])
        # Some inherited rows lack source hashes; snapshot them without claiming
        # that this establishes the provenance of a previously compiled object.
        if row["source"] not in protected:
            protect(protected, row["source"])
    protect(protected, NORMAL / BINARY)
    protect(protected, NINJA)
    protect(protected, NORMAL / "build.ninja")
    protect(protected, NORMAL / "CMakeFiles/rules.ninja")
    resources = resource_hashes(BASE)
    for name, expected in resources.items():
        protect(protected, BASE / name, expected)
    verify(protected)

    runtime_rows = [r for r in objects if Path(r["source"]).name == "semantic_runtime.cpp"]
    game_rows = [r for r in objects if Path(r["source"]).name == Path(GAME_SOURCE).name]
    require(len(runtime_rows) == len(game_rows) == 1, "unique two-TU replacements required")
    runtime_row, game_row = runtime_rows[0], game_rows[0]
    templates = [c for c in old["compile_commands"] if source_arg(c) == runtime_row["source"]]
    require(len(old["compile_commands"]) == 4 and len(templates) == 1,
            "pinned four-TU runtime command template required")
    runtime = list(templates[0])
    old_runtime = Path(runtime_row["source"]).parent
    require("-I" + str(old_runtime) in runtime, "original runtime headers missing")
    runtime.insert(1, "-I" + str(prepared / "runtime"))
    runtime[runtime.index("-c") + 1] = str(prepared / RUNTIME_SOURCE)
    runtime[runtime.index("-o") + 1] = str(out / "objects/semantic_runtime.o")
    check_flags(runtime)

    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = str(ROOT / "sysroot/usr/lib/x86_64-linux-gnu")
    # -t compdb reads the existing graph; it does not invoke Ninja build rules.
    compdb = subprocess.check_output([str(NINJA), "-C", str(NORMAL), "-t", "compdb"],
                                     cwd=NORMAL, env=env, text=True)
    candidates = []
    for record in json.loads(compdb):
        command = shlex.split(record["command"])
        if "-c" in command and "-o" in command and Path(source_arg(command)).name == Path(GAME_SOURCE).name:
            candidates.append((record, command))
    require(len(candidates) == 1, "unique shard 158 Ninja compile command required")
    record, template = candidates[0]
    require(Path(record["directory"]).resolve() == NORMAL.resolve(), "unexpected compile directory")
    require(Path(source_arg(template)).resolve() == (PRIVATE / "project/generated" / Path(GAME_SOURCE).name).resolve(),
            "unexpected original shard source")
    includes = [Path(game_row["source"]).parent, PRIVATE / "project/generated", old_runtime,
                PRIVATE / "psxrecomp-visual-wait-admission-v1/runtime/include"]
    shard = shard_command(template, includes, prepared / GAME_SOURCE,
                          out / "objects/SLPS_025.30_full_158.c.o")
    jobs = [runtime, shard]
    link = list(old["link_command"])
    require(len([x for x in link if x.endswith(".o")]) == 469, "469 linked objects required")
    require(set(x for x in link if x.endswith(".o")) == {r["object"] for r in objects},
            "base object map/link mismatch")
    require(link.count("-o") == 1, "one link output required")
    require(not any(x.startswith(("-flto", "-ffast-math")) for x in link), "unsafe link flags")
    for row in objects:
        row["action"] = "reuse"
    for row, command in zip((runtime_row, game_row), jobs):
        require(link.count(row["object"]) == 1, "one link replacement required")
        target = command[command.index("-o") + 1]
        link[link.index(row["object"])] = target
        row.update(old_source=row["source"], old_object=row["object"],
                   old_object_sha256=row["object_sha256"], source=source_arg(command),
                   object=target, action="replace")
    link[link.index("-o") + 1] = str(out / BINARY)
    link = ["-Wl,--dependency-file=" + str(out / "link.d")
            if x.startswith("-Wl,--dependency-file=") else x for x in link]
    for command in jobs + [link]:
        protect(protected, Path(command[0]))
    for argument in old["link_command"][1:]:
        if not argument.startswith("-") and (argument.endswith(".a") or ".so" in Path(argument).name):
            path = Path(argument)
            protect(protected, path if path.is_absolute() else NORMAL / path,
                    protected.get(str(path if path.is_absolute() else NORMAL / path)))
    verify(protected)

    out.mkdir()
    (out / "objects").mkdir()
    write_json(out / "shard-compile-template.json", record)
    plan = {
        "schema": "srw-voice-omit-o2-v1", "protected_inputs": protected,
        "compile_commands": jobs, "link_command": link, "working_directory": str(NORMAL),
        "base_binary_sha256": PINS[BINARY], "prepared_manifest_sha256": sha(prepared / "manifest.json"),
        "compile_count": 2, "replace_count": 2, "reuse_count": 467, "link_count": 469,
        "optimization": "O2", "headers_unchanged": True,
        "modified_source_shards": [Path(GAME_SOURCE).name],
        "runtime_headers": str(old_runtime), "resources": resources,
        "hermetic_build": False, "dependency_limitations": LIMITATIONS,
    }
    write_json(out / "build-plan.json", plan)
    try:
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
            row["object_sha256"] = sha(row["object"])
            row["source_sha256"] = sha(row["source"])
        require(sum(r["action"] == "replace" for r in objects) == 2, "replacement count changed")
        write_json(out / "object-map.json", objects)
    finally:
        # Also check preservation if a compiler/linker fails. A partial output
        # remains for diagnosis and is never accepted as a successful build.
        verify(protected)
        require(resource_hashes(BASE) == resources, "original resource inventory changed")
        write_json(out / "protected-validation.json", {
            "schema": "srw-voice-omit-protected-validation-v1",
            "protected_inputs": len(protected), "protected_inputs_unchanged": True,
            "original_resources_unchanged": True,
        })
    result = {
        "schema": "srw-voice-omit-build-validation-v1", "binary_sha256": sha(out / BINARY),
        "compiled": 2, "replaced": 2, "reused": 467, "linked": 469, "O2": True,
        "headers_unchanged": True, "protected_inputs": len(protected),
        "protected_inputs_unchanged": True, "original_binary_unchanged": True,
        "original_objects_unchanged": True, "original_sources_unchanged": True,
        "original_resources_unchanged": True, "copied_resources_verified": True,
        "runtime_executed": False, "hermetic_build": False, "dependency_limitations": LIMITATIONS,
        "build_plan_sha256": sha(out / "build-plan.json"),
        "object_map_sha256": sha(out / "object-map.json"),
        "protected_validation_sha256": sha(out / "protected-validation.json"),
        "shard_compile_template_sha256": sha(out / "shard-compile-template.json"),
    }
    write_json(out / "build-validation.json", result)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
