# Stock vs UI native startup rendering

## Result

The isolated unmodified-input PS1 stock baseline builds and reaches the title screen. The unchanged UI native binary also reaches the title screen.

The settled four-line Japanese copyright scene is **pixel-identical** between stock and UI: 0 differing RGB pixels out of 73,600 (320 × 230). Both captures have RGB SHA-256 `511f1bd2514138594eaada13be0b039e1b50db9dbbb38fd48d4d9a69c573c907`.

The earlier UI capture with thin/clipped lettering is not evidence of a persistent rendering defect. A stock capture also shows horizontal lines during this scene's transition, followed by fully legible lettering. The blue textured background appears in stock too. This comparison does not demonstrate a UI-only failure in the sampled intro scene.

## Evidence (all screenshots remain private)

Paths are relative to `srw-linux-20261018/`.

- Original UI sample: `private/run017/restored_normal.png`
- Stock intermediate text state, 45 wall-clock seconds: `private/run-stock003/stock_045s.png`
- Stock settled copyright scene, 50 seconds: `private/run-stock003/stock_050s.png`
- UI settled copyright scene, 50 seconds: `private/run-stock-ui001/ui_050s.png`
- Stock title screen, 180 seconds: `private/run-stock002/stock_180s.png`
- UI title screen, 180 seconds: `private/run-stock-ui001/ui_180s.png`

Both title captures show a legible Japanese logo and coherent city scene. They are not pixel-identical: the animated background differs, and the emulated frame numbers were not synchronized. Pixel equality of the copyright captures is an observed image comparison, not a claim of verified frame-exact execution.

## Reproduction and isolation

- Stock project: `private/project-stock/`; generated from the retained stock disc, not from UI-generated code.
- Stock boot EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`.
- Stock native binary SHA-256: `3f56f9b899779f385bf82fc2a3a593bb8fa1aa9034d95670a95a51fee79fd1d0`.
- UI native binary SHA-256: `a7d99fbf3a3cd0943dd7fe92694e66c3d16f3eb5e8cf40a80d105e481b915a12`, rechecked unchanged after testing.
- Toolchain checkout: psxrecomp `53a057f548cd1f93f1b4d8300caaeded72f4160d`, with the same pre-existing local runtime compatibility changes used by the UI prototype.
- Debug build; SDL2 dummy video/audio; software renderer; OpenGL/Vulkan disabled; same OpenBIOS image and ENHANCED execution identity.
- At most two build jobs, one running game instance. Cold starts use separate new memory-card directories. No controller input, new diagnostics, runtime-source edits, or generated-code patches were used.
- The UI test used a separate byte-identical copy under `private/project-stock/ui-reference-build/`, so launching it did not write into the original UI build directory.
- Harnesses, configure/build logs, and source manifest are under `private/project-stock/`; per-run screenshot receipts, logs, and automatic exit reports are in their corresponding `private/run-stock*/` directories.

## Limits

- This verifies sampled startup/intro rendering only; it does not establish gameplay, controls, save compatibility, SFC-core integration, full conversion parity, or PortMaster readiness.
- These are native recompiled builds **with interpreter fallback activity**, not interpreter-free execution. The stock 180-second automatic exit report records 93,735 interpreter overlay/dirty-block dispatches; the UI 180-second report records 104,684. Both report zero unsupported mid-block instructions. These counts do not measure interpreter time share.
- The quit command returned an erroneous-looking busy response, but all four processes exited normally with status 0; automatic exit reports identify `tcp_quit`. This is not evidence that gameplay froze.
- Captures use wall-clock time and canonical software display pixels; emulated frame numbers were not synchronized, and no physical display/audio output was tested.

Exact file hashes and comparison metrics are recorded in `comparison.json`. Game-derived code, binaries, and screenshots were not published.
