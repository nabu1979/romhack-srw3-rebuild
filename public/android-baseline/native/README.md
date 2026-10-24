# Android native baseline (source integration draft)

Final skip v25 is the unchanged guest-behavior baseline. This directory contains authored build adapters only: no game-generated C, media, saves, or binary. Android tooling/license approval is separate; no SDK/NDK download or license acceptance is performed by these scripts.

`prepare.py --root <verified workspace>` makes only fresh private copies at `private/android-baseline`. It validates the final candidate snapshot, preserves the old Linux/PortMaster tree, changes the private runtime target from executable to SHARED, and adapts the already no-listener owner main to app-private paths. All candidate/generated/runtime/SDL/WebP/libchdr objects must be recompiled with Android NDK; Linux AArch64 objects and shared libraries are not Android-compatible.

The app contract is `jp.nabu.srw3.GameActivity.nativePrepareRuntime(String canonicalAbsoluteRoot)`, called after SDL2/main loading and before SDL_main. It establishes chdir and SRW_ANDROID_ROOT; Java must stop launch on exception. Root is `<filesDir>/runtime`. Native exe_dir and argv[0] are anchored to this directory, not app_process/APK/native-library location. Existing CLI accepts absolute `--game`, `--disc`, `--bios`, `--memcard-dir`, `--renderer software`, `--no-launcher`. CHD remains outside the APK. Immutable BIOS/config/assets/profile are copied by app setup; saves/settings must never be overwritten by asset installation.

Expected native output is libmain.so, libSDL2.so and NDK libc++_shared.so. `libmain.so.execution.json` plus generated `psx_execution/SRW3_UI_Native_Prototype/manifest.json` are packaged as immutable companions after actual build readback. SDL_main and JNI prepare symbol must be exported. Native graph remains ENHANCED/BLOCK_CYCLES/NATIVE_BUILD compatible, software-only GPU, no runtime socket/sampler startup, no overlay compiler, no touchscreen implementation or new HLE.

`configure.sh` requires explicitly approved NDK root/API and pinned WebP source. It configures only; build is a separate `cmake --build build/android-baseline --parallel 2` after graph review. Dependencies are offline source targets, NDK zlib/dl/log/android, with no Debian runtime or desktop pkg-config search. All static dependencies must be PIC. ELF inspection must reject GLIBC/GLIBCXX version imports, Linux interpreter, absolute rpaths, host libraries, missing 7 bridge callbacks, missing SDL_main/JNI export. APK ABI and native load are separate from compile success. Shared libraries request 16KiB max page alignment; actual ELF/APK alignment still needs validation.

Portability review boundaries: POSIX/ucontext host diagnostics, desktop overlay/process helpers, static dependency PIC, source CMake post-build staging for a shared target, and Android suspend/SDL lifecycle. No broad stubs or relaxed guest guards are authorized by this recipe. Compiler failures must be diagnosed individually. Official SDL2.32.4 full source is now acquired (archive SHA f15b478253e1ff6dac62257ded225ff4e7d0c5230204ac3450f1144ee806f934); its 9 Java files match official tag Git blobs. An unused legacy Ant manifest differs in the release archive and is explicitly excluded. WebP fixed commit 4fa21912338357f89e4fd51cf2368325b59e9bd9 archive matches framework SHA923f3382a47a2af185c3240c954cf004428b237bd7317413a95146d01eb4b94b. Initial offline config required staging this already-verified tar even with source path; no fallback download was enabled. An initial graph audit falsely required PIC on unused CHDR executable benchmark; it was corrected to allow PIE only there, and build targets only the native library.

Android API26 lacks timespec_get (NDK documents API29). The private DMA host-diagnostic timestamp uses equivalent CLOCK_REALTIME instead; guest DMA computation is unchanged. Android bionic also lacks ucontext APIs. An Android ARM64 cooperative fiber backend replaces only that target source, preserving psx_fiber API and original Win/POSIX backend. It saves x19–x30/SP/d8–d15/FPCR/FPSR on separate aligned stacks, preserves x18/platform TLS, enforces thread ownership and overflow checks, and aborts on forbidden entry return. It does not switch signal masks. SVE/SME PCS and ShadowCallStack are unsupported and rejected. Same backend passed bounded LinuxAArch64/QEMU stack/register/FP-state/longjmp/owner checks; this is not an Android device runtime claim. NDK build status and ELF results must be consulted separately; no runtime success is inferred from compilation.

## Verified native build checkpoint

NDK30.0.16248370/API26/arm64-v8a all-fresh build completed; 834 compile-graph entries were audited (includes dependency/unused test targets, not 834 game TUs). Final shared link enforces no-undefined/fatal warnings. ELF audit verified main/SDL2/libc++ closure, no glibc imports or TEXTREL, non-executable GNU_STACK, 16KiB LOAD alignment, SDL_main/JNI/7 bridge exports, and preserved PortMaster binaries. Exact binary hashes are in BUILD_SUMMARY.json. Android emulator/device execution and actual pad/audio are not claimed. Original main shared object includes debug sections; packaging may strip a separate staged copy, with its own hash/ELF audit, never overwrite the native-build original.

## 起動修正（APK 0.2）

初版は本人の端末でCHD取込み後のPlayが終了した。端末ログ未取得のため、その原因はまだ確定していない。読取りで確定した別の欠陥として、SDL所有のargv[0]を一時的なC++文字列へ置換していたため、SDL_main復帰後にSDLが無効なポインタを解放する問題を修正した。新実装はローカルの引数ポインタ配列だけを変更し、SDLの元配列と各文字列を保持する。Androidの正当なapp-privateパス別名もrealpath後のディレクトリとして受容する。

JNI準備時にapp-private `logs/startup.log` を作り、stdout/stderrを上限1MiBで記録する。超過分を読み捨てて実行を妨げず、新プロセスの初回だけtruncateする。同プロセスのActivity再作成では現在のログを保持する。これは元実行時診断出力であり、保存データや媒体のコピーではない。異常終了直前のpipe内未転送バイトは失われる場合がある。

局所host試験で元argvの解放安全性と2MiB入力のdrain・1MiB出力上限を確認。Androidの2TU再ビルド／ELF閉包・16KiB配置監査は成功したが、端末上で今回のPlay終了が解消したとはまだ主張しない。元APK／nativeバイナリは保存済み。実行profile sidecarとmanifestは初版APKと同一bytes、SDL2とlibc++も不変。

## APK 0.3 native差分

- `apply_rearm_fix.py --root <復元root>` はAndroid private snapshot作成後、configure/build前に実行する。最終v25の旧5ファイルhashとレビュー済み`android-rearm-fix-v26`の新hashを両方確認し、元snapshot/nativeを保全してからInput/Binding/bridgeを置換する。通常終端でのsource観測不一致後に終了証拠が失われる問題への限定修正。今回の端末症状と同じ原因と断定しない。新headerに依存するnative_sourceも再compileする。
- `prepare.py` は `apply_pixel_present.py` を呼び、Android mainだけnearest描画へ変更する。実drawable内に**元画像の同一整数倍率**で中央配置し、黒余白を残す。従来の非整数logical拡大と4:3への非均一stretchは使わない。出力が元画像より小さい場合だけ、切取りを避けるnearest fitへ退避する。400組の純粋配置試験で範囲内／共通整数倍率を確認した。画面の実見は端末待ち。
- JNI準備で既存`PSX_FPS_TELEMETRY=1`と`PSX_SRW_NATIVE_SKIP_AUDIT=1`を有効化。AndroidではFPSの画面上ラベルを追加せずログのみ記録する。1秒単位のFPSはguest vblank速度で、必ずしもdisplay present頻度ではない。ログは既存1MiB上限内。ゲームの速度目標やvsync/pacer、source guardは変えない。
- native6関連TUの増分compile/linkとELF監査は成功。Machine/Displayは変更なし。SDL2/libc++と実行profile sidecarは以前のAPKと同一。APKの組立／署名／配布／端末での再確認は別工程。

参考として既存SHA実装のx86局所計測はsmall8span1708Bが約27µs/組、strong4span824232Bが約11.3ms/組だった。端末測定でも全proof測定でもなく、Android性能や改善量の推定に使わない。source検証は削除していない。

## APK 0.4 メニュー表示補正

Androidのsavestateパネルだけ、上部の`F7 MENU`を`MENU`へ変更し、最下段のデスクトップキーボード専用案内を隠す。既存の方向／ロード／保存／戻るのパッド表示は保持する。`apply_menu_labels.py`が固定元源SHAと2箇所の本文を照合し、private frameworkだけに適用する（prepareから呼び出す）。実build graph中の`psx_savestate_menu.c` 1TUのみ再compileし、ELF監査に合格した。nativeの終了／カードflush経路は変更していない。Java側の初期画面復帰・別プロセス化は別担当の記録を参照する。端末動作は未確認。

## Android FPS計測の是正（compileのみ、統合link待ち）

本人提供ログの従来`[FPS] frames: 0`は実速度0を意味しない。debug有効ビルドのままlistener初期化を省いたowner版では、frame更新を委譲するdebug recorderに履歴bufferがなく、通常経路で増分前にreturnするためだった。FMVでは別に増分するので、既存frameへ無条件加算する修正も行わない。

`apply_frame_telemetry.py`は元mainのexact SHAを確認して、Androidだけ独立したvblank callback数と通常software RenderPresent完了数を追加する。同じ単調時刻の約1秒窓で別々に記録し、guest/debug frame、ゲーム速度、guardには触れない。これは端末display refreshや新規ゲーム画像数の測定ではない。pauseを含むwall時間窓であり、停止中の低下を処理性能低下と混同しない。画面ラベルやlistenerを追加しない。

局所count model（独立回数・共通窓・短い窓・zero frequency・pause・clock rebase）成功、Android mainの隔離object compile成功。旧v4のlinked binaryは不変で、combined link／APK化／端末性能改善はまだ未確認。

## APK v5 診断版のnative統合

上記独立counterと`android-shared-dispatch-v27`の観測専用Bindingを統合し、native link／ELF監査を完了した。これは□不具合のguard緩和や性能修正ではない。v27は最初の失敗箇所・capture mask・wide sub／indirect targetを記録し、元のfail/cancel条件を保持する。JNI先頭ログのrevisionは`android-v25-v5-diagnostics`。画質・renderer・Machine・Displayはv4から変更しない。

復元時は元v25のprivate sourceを`prepare.py`で作成し、既存`apply_rearm_fix.py`の5ファイル差替え後、`apply_shared_diagnostics.py`でv27の2ファイルをexact旧／新hash照合して適用する。後者は`private/android-v5-originals/candidate`の保全済み基準も要求するため、前段source／実行物の保存工程なしで単独実行できない。全Input／Binding／bridge／native_sourceが同じBinding headerを見る。初回4TUのcompile後、診断2fieldsの追記だけをBinding1TUへ再compileした。未配布の中間binaryと旧v4は保存した。

最終結果はBUILD_SUMMARYの`android_v5_diagnostics`参照。APK生成／配布は別工程。端末での性能改善・□解消は未確認。既存global frame counterは今回の独立診断では変更していない。元counterは条件付きturbo-load／widescreen判定にも使われるため「全て診断専用」とは扱わず、未有効条件を今回症状の原因と断定しない。

### v5 audio observation addendum

`apply_audio_telemetry.py` follows the frame-telemetry patch. The same one-second Android log window samples the existing audio output API: availability, legacy mode, host sample rate, last observed fill and target (ms), cumulative underrun events, overflow-dropped source frames, and signed DRC ratio correction. The plain DRC statistics are copied under the existing SDL audio-device lock and the lock is released before logging. Callback/present cadence and audio-buffer health remain separate observations; fill is not measured device latency. Intentional mute/pause may affect counters. No audio algorithm, guest pacing, renderer, or safety guard is changed; device performance/audio outcome is still unverified. The pre-audio v5 binary remains privately preserved.

### Android v6 player withdrawal integration

`apply_relative_withdrawal.py` applies the reviewed v28 Binding/Machine sources over the v5 unified candidate, preserving the old binary/source first. Input, Binding, bridge, native_source and Machine are rebuilt against the same headers; JNI changes only the revision line to `android-v25-v6-player-withdrawal`. This repairs finite authenticated player-base1/enemy-base6 withdrawal continuation; it does not permit arbitrary stack bases. Audio observation, timing, renderer, nearest/integer scaling, Display and assets are unchanged. Compile/ELF audits passed; device success is not established by this build.

### Android v7 integration

Recovery order after the v6 baseline: `apply_lifecycle_diagnostics.py --root ...`, then `apply_window_template.py --root ...`, incremental NDK build, and `audit_v7_integration.py --root ...`. These recipes require the documented private recovered baseline and exact hashes; they do not contain game data or recreate a project from the public files alone. The lifecycle recipe invokes `apply_phase_timing.py` and updates only the JNI revision string.

The final integration rebuilds eight translation units: Input/Binding/bridge/native_source/Machine, private generated shard125, host main, and JNI. The v30 shard has only one declaration and one call after the existing slice boundary at the background builder; removing those additions exactly reconstructs the original source. The old v6 binary, source and eight object snapshots are retained privately. Existing shard116 and five overlays remain unchanged.

v30 repairs the owned background template at its actual builder; its local two-skip→weapon-menu comparison is x86 evidence, not Android device success. v29 and timing add observations, not a remedy for the newly observed phase8 rearm rejection. Audio processing, guest cadence, nearest/integer scaling, Java, and immutable companions are unchanged.

Timing fields are milliseconds accumulated in the same one-second wall-time window: `guest_between_vblank_ms` includes scheduler/OS waiting and guest-side GPU work; `sw_prepare_upload_ms` includes normal software scanout/readback, upload and draw enqueue, not all GPU rasterization; `present_wait_ms` uses the existing RenderPresent timestamps; `pacer_wait_ms` uses existing pacing timestamps. Blank/early-return rendering and other unclassified work are not fully covered. Pause and boundary-crossing segments can affect attribution, so these are neither CPU utilization nor percentages summing to 100%. No per-VM clock probes were added.

### Android v8 moved-attack caller correction

`apply_moved_attack.py` follows the v7 integration and applies the reviewed v31 sources. The exact stationary caller 0x80011375 and moved caller 0x8001128D share one helper across Input, Binding diagnostics and Machine; arbitrary caller/depth acceptance is not added. The five candidate translation units use the same headers and JNI changes only its revision to `android-v25-v8-moved-attack`. `audit_v8_integration.py` checks the old v7 binary/snapshot, 724 otherwise unchanged object/source entries, source pins, ELF closure and existing window hook.

Local x86 run271 exercised the moved-caller Square path through display, restoration, original commit and MAP; comparison with normal run270 retained selected state equality except display scratch. This is not Android device proof. v30 window repair, full125, Display, audio, nearest/integer graphics and phase timing are retained unchanged. Private restore paths and fixed baselines remain prerequisites; no generated game material is included in these recipes.
