# SRW3 aarch64 ABI低下案と静的監査

調査日: 2026-10-18。対象は既存の Debian trixie/GCC14 クロスリンク実験。

## 結論

- 現実行ファイルの要求上限は **GLIBC_2.38 / GLIBCXX_3.4.30 / CXXABI_1.3.13**。
- 同じ sysroot の `DT_NEEDED` を47本追うと、数値上限は **GLIBC_2.39**。SDL2 → PulseAudio → libsystemd の `exp10@GLIBC_2.39` が追加原因になる。
- 前の監査は `.gnu.version_d` の「提供する版」と `.gnu.version_r` の「必要な版」を混在させていた。旧JSONは変更せず、分離監査を追加した。
- 最小変更で古くするなら Bookworm/GCC12/GLIBC2.36。ただし実機対象が未確定の PortMaster 向けに、2.36を最終到達点とする根拠はない。
- **次の互換性実験の目標は Bullseye/GCC10 を使う GLIBC ≤2.31 / GLIBCXX ≤3.4.28 / CXXABI ≤1.3.12** がよい。これは合格ゲートであり、まだ達成値ではない。
- SDL2 は Bullseye の 2.0.14 では二つのAPIが足りない。時刻と描画の意味を保つには、公式Debian由来の新しいSDL2ソースを古いsysrootで別ビルドする案を優先する。局所互換も可能だが限界がある。
- ここでは ELF実行、コンパイル、ライブラリ導入、OCI実行、GitHub更新をしていない。PortMaster実機の起動・速度・操作・表示・音・ゲーム動作の成功は示していない。

## 成果物

- `audit_version_requirements.py`: host `readelf` のみを用いる再利用可能な監査。対象ELFと `ldd` は実行しない。
- `current-elf-abi.json`: 同じ既存実行ファイルと47本の静的依存を再監査。providerごとの要求、提供version node、未定義symbol、SHA256、依存edgeを保存。
- `validation.json`: parser分離、数値sort、既存ELFとの同一性、47依存、最高要求symbol、package依存constraintの再検査。
- `bullseye-toolchain-packages.json`: amd64 hostのGCC10 cross toolchain宣言依存closure。32 package、175,171,492 byte。
- `bullseye-target-packages.json`: arm64 sysroot開発用宣言依存closure。226 package、94,449,618 byte。
- `*.main-only.json`: security index merge前の比較用履歴。次段階の選択には使わない。
- `newer-sdl-source-candidate.json`: 公式Debian SDL2 2.26.5のDSCを読んで得た候補source archive URLとSHA256。archive未取得。DSC署名未検証。
- `trixie-sdl-source-candidate.json`: 現構成と同系列のSDL2 2.32.4 source候補。DSCのBuild-Dependsも保存。archive未取得、DSC署名未検証。

## 1. 現ELFの要求と起源

対象: `private/project-aarch64/build/SRW3_UI_Native_Prototype`

SHA256: `e3b13dca2172f9c5412db275acd0b927406a4e342fe6ae51f555d3be945d479a`

| Version | 実際の未定義symbol | 起源・意味 |
| --- | --- | --- |
| GLIBC_2.38 | `__isoc23_strtol`, `__isoc23_strtoul`, `__isoc23_strtoll`, `__isoc23_strtoull`, `__isoc23_sscanf` | trixie glibcヘッダのC23リダイレクト |
| GLIBC_2.35 | `hypot` | `runtime/src/ws_aspect_cone_math.c:26`。古いlibmに対して再リンクすれば古い既定symbol版を選べる可能性があり、数学関数自体を削る理由にはならない |
| GLIBC_2.34 | `__libc_start_main`, pthread各種、`dlopen/dlclose/dlsym/dladdr/dlerror` | startupとlibc統合後の既定symbol版。通常のクリーン再ビルド対象 |
| GLIBC_2.33 | `stat` | 新sysrootの既定symbol版 |
| GLIBC_2.32 | `__libc_single_threaded` | libstdc++14の `ext/atomicity.h` が `sys/single_threaded.h` の存在を見て参照する |
| GLIBC_2.29 | `pow` | 現libmの既定symbol版 |
| GLIBCXX_3.4.30 | `std::condition_variable::wait(std::unique_lock<std::mutex>&)` | `hd_texture_pack.cpp.o`, `duckstation_texture_pack.cpp.o` |
| GLIBCXX_3.4.29 | `std::__throw_bad_array_new_length()` | GCC11以後のlibstdc++ヘッダ由来になり得る。C++標準dialectだけ下げても消えない |
| CXXABI_1.3.13 | `std::__exception_ptr::exception_ptr::_M_addref/_M_release` | C++例外ABI |
| OPENSSL_3.0.0 | EVP SHA256 API | `psx_sha256_file.cpp` の任意のnative hashing backend |

`nm -A --undefined-only` によるobject照合で、C23参照は主に `main.cpp`, `config_loader.cpp`, `mod_packages.cpp`, `cue_sheet.cpp`, `iso_reader.cpp`, `projection_scale_config.cpp`, `text_xlate.cpp`, `psx_netplay.c` に存在した。生成されたゲームCにC23言語機能が必要だという証拠ではない。

### C23を要求しているのは言語標準ではない

`runtime/runtime.cmake:1667` は `c_std_11` と `cxx_std_17` を指定している。既存compile_commandsの471件に明示的な `-std=c23` はない。既存CMake compiler検出ログにはG++がcc1plusへ `-D_GNU_SOURCE` を渡す記録がある。また `psx_netplay.c:1-3` はLinuxで `_GNU_SOURCE` を定義する。

trixie側 `usr/include/features.h:211-220` は `_GNU_SOURCE` から `_ISOC23_SOURCE` を有効化し、同ファイル488行以降の `__GLIBC_USE_C23_STRTOL` と `stdlib.h:213` 以降が `strtol` 系を `__isoc23_*` に振り向ける。

したがって `-std=c11` の追加、`-std=c++17` の指定、実行時に古いlibcへ差し替えるだけでは足りない。**古いglibcヘッダ・startup files・libm/libc、対応するC++ヘッダとlibstdc++を一貫して選び、全objectを作り直す**。予約済glibc内部macroの無理な上書きやsymbol名書換えを互換策にしない。

## 2. 依存closureの補足

直接依存は `libcrypto.so.3`, `libSDL2-2.0.so.0`, `libz.so.1`, `libwebpdecoder.so.3`, `libstdc++.so.6`, `libm.so.6`, `libgcc_s.so.1`, `libc.so.6`。

| ライブラリ | 真の最大数値GLIBC要求 | 注意 |
| --- | --- | --- |
| libcrypto.so.3 | 2.38 | OpenSSL3.5を提供することと、このゲームがOpenSSL3.5を要求することは別 |
| libSDL2-2.0.so.0 | 2.38 | C23、`strlcpy/strlcat/wcslcpy/wcslcat`、`fmod/fmodf` 等 |
| libstdc++.so.6 | 2.38 | `__isoc23_strtoul`。GLIBCXX3.4.33は提供側上限であり、このゲームの要求は3.4.30 |
| libgcc_s.so.1 | 2.35 | `_dl_find_object` |
| libwebpdecoder.so.3 | 2.34 | 現trixie binaryを残したまま2.31化はできない |
| libz.so.1 | 2.17 | 単体では上限原因ではない |
| libsystemd.so.0 | 2.39 | `exp10`。`libSDL2 → libpulse → libdbus-1 → libsystemd` および `libpulsecommon → libsystemd` |

SDL2はALSA、PulseAudio、X11、DRM/GBM、Wayland、xkbcommon、libdecorを `DT_NEEDED` に含む。ゲームのOpenGL/VulkanをOFFにしても、このSDLビルドの依存は消えない。さらにGPUドライバ、音声plugins、OpenSSL providers、NSS等の `dlopen` 読込みは本監査の外である。

実際にmainはSDL_CreateRendererの `SDL_RENDERER_ACCELERATED` を優先する。PSX側software GPU設定であっても、画面への転送にはSDL側KMSDRM/GLES/GBM等が必要になり得る。依存数だけを減らす目的で必要なdisplay backendを切らない。

既存sysrootの全47本にはversion nodeの不一致がなかった。ただし **数値上限2.39はこの集合を任意のglibc2.39機にコピーしてよいという意味ではない**。同梱libmは `GLIBC_PRIVATE` と `GLIBC_ABI_DT_RELR` にも依存し、glibc/loader間の私有ABIがある。古い本体へ新しいlibc/libm/loaderだけを混ぜない。

現RUNPATHは `/usr/lib/aarch64-linux-gnu`。配布時のライブラリ検索設計、`$ORIGIN` またはPortMaster launcherが与える探索path、実際に読み込まれるSDLの版を別途決める必要がある。

## 3. Debian候補比較

| 候補 | 根拠付き上限目標 | 変更量と判断 |
| --- | --- | --- |
| Bookworm/GCC12 | GLIBC≤2.36、GLIBCXX≤3.4.30、CXXABI≤1.3.13 | 最小の中間確認。SDL2 2.26.5が二APIを提供。だが旧firmwareの2.31等には足りない可能性 |
| Bullseye/GCC10 | GLIBC≤2.31、GLIBCXX≤3.4.28、CXXABI≤1.3.12 | 次のABI実験として推奨。SDL2とWebP接続の調整が必要。具体的目標機のglibcが2.31未満ならさらに下げる必要がある |

GCC公式ABI表はGCC10→GLIBCXX3.4.28/CXXABI1.3.12、GCC12→3.4.30/1.3.13と対応づける。これは最大提供版であり、再ビルド成果物の実際の要求が同じ最大版になるとは限らない。[GCC ABI Policy](https://gcc.gnu.org/onlinedocs/libstdc++/manual/abi.html)

Debian package metadata: [Bullseye libc6](https://packages.debian.org/bullseye/arm64/libc6)、[G++10 cross](https://packages.debian.org/bullseye/g%2B%2B-10-aarch64-linux-gnu)、[Bookworm libc6](https://packages.debian.org/bookworm/arm64/libc6)、[Bookworm SDL2](https://packages.debian.org/bookworm/libsdl2-dev)。

### lifecycleと取得可否

Debian 11 LTSは2026-08-31に終了し、9月以降Debianによる追加security updateはない。古いABIビルド環境として利用することと、古いOSや依存を現役の安全な配布物とみなすことを分ける。[Debian公式終了告知](https://www.debian.org/News/2026/20260831)

本manifestのURLは取得済signed indexの `Filename` とofficial originから生成したexact URLで、各packageの現在の取得可否はこの調査では未検証。親タスクからsecurity側libc6 u14のpool URLが404と報告された。公式archive等で同一SHA256の実体を確認する作業は親タスクが実施中。元indexのURL、実際の取得URL、size/SHA検証を分けて記録し、無断で古い版に落とさない。

11:20 UTC時点の親タスク報告では、archive.debian.org/debian-security上の同名packageにHEAD 200を確認し、元SHAを維持した取得へ進んでいる。これはこの調査自身によるpackage内容検証の代わりにはしない。

## 4. Bullseye用の最小構成方針

1. Toolchainとtarget sysrootを別の新directoryへ展開し、既存trixie rootとbuild treeを保持する。公式packageのsize/SHA256を検証してから展開する。maintainer script、target helper、ldconfigを実行しない。
2. `gcc-10-aarch64-linux-gnu`, `g++-10-aarch64-linux-gnu`, `binutils-aarch64-linux-gnu` とその宣言依存を選ぶ。GCC10 cross C++ headersとarm64-cross runtimeは同じcross package系列とする。
3. arm64 native sysrootは `libc6-dev`, `libstdc++6`, `libgcc-s1`, `libsdl2-dev`, `zlib1g-dev`, `libwebp-dev` をrootにする。226本はSDL開発packageが広いdev stackを要求するためで、配布payloadの本数ではない。
4. Fresh CMake buildにして、toolchain C/CXX compilerとsysrootを新rootへ向ける。`PKG_CONFIG_LIBDIR` と `PKG_CONFIG_SYSROOT_DIR` も新rootに限定。host pkg-configを使い、arm64のpkg-configやgeneratorは実行しない。
5. 現project CMakeにはtrixieのinclude、multiarch include、WebPの絶対library pathが直書きされている。すべて変数化・置換し、`CMAKE_FIND_ROOT_PATH_MODE_{LIBRARY,INCLUDE,PACKAGE}=ONLY` とする。最終compile/link commandでstartup files、C/C++ headers、libstdc++/libgccが新しいtrixie rootへ漏れていないか調べる。
6. CMakeの`-L`と`-rpath-link`は新target rootへ。GCCのcross標準探索pathもあるため `--sysroot` だけで分離完了とはみなさずverbose linkで確認する。host compilerを動かすために古いtarget libcやhost libcを広く `LD_LIBRARY_PATH` へ追加しない。
7. OpenSSLはfresh configureで `CMAKE_DISABLE_FIND_PACKAGE_OpenSSL=TRUE` にする。`psx_sha256_file.cmake` はOpenSSLをQUIETで探し、見つからないと既存portable SHA256が使われる。ソースの `PSX_SHA256_FILE_PORTABLE` macroだけではCMakeのlink指定まで消える保証がない。再ビルド後に `libcrypto.so.3` がDT_NEEDEDから消えたこととhash一致を確認する。
8. WebPは現 `libwebpdecoder.so.3` 絶対pathを外し、old sysrootの `pkg-config libwebp` / imported targetでheaderとlibraryを同じ版から取る。Bullseyeのlibwebp-devはlibwebp6、Bookwormではlibwebp7を使う。使用APIはWebPGetFeaturesとWebPDecodeRGBAInto。古いheaderで再compileし、PNG/JPEG/WebP texture testsを実施する。libwebpdecoderのSONAMEだけ別名symlinkにしない。[Bullseye metadata](https://packages.debian.org/bullseye/libwebp-dev)、[Bookworm metadata](https://packages.debian.org/bookworm/libwebp-dev)
9. SDLは次節の二案から選ぶ。古いDebian SDL binaryを端末へ無条件配布せず、端末側が提供するSDLと音声/表示stackの契約を確認する。

## 5. SDL二APIの局所互換案と新SDL source案

`SDL_GetTicks64` と `SDL_RenderSetVSync` はどちらもSDL2.0.18以降。Bullseye2.0.14にはない。[SDL GetTicks64](https://wiki.libsdl.org/SDL2/SDL_GetTicks64)、[SDL RenderSetVSync](https://wiki.libsdl.org/SDL2/SDL_RenderSetVSync)

### 優先案: 新SDLを古sysrootでビルド

公式Debian SDL2 2.26.5 sourceをbullseye sysrootでビルドすれば、ゲーム側のAPIの意味を変えずに2.31目標を試せる。候補source archiveは `newer-sdl-source-candidate.json` に記録済み。signed Sources index/DSCとの一致を確認してから取得・ビルドする。

現構成と同じSDL2.32.4 sourceを旧sysrootへ向ける案も有力。source版番号そのものがGLIBC floorを強制するわけではなく、実際に参照したAPIとビルドheaders/libsによって決まる。現SDL版と修正を維持しやすいので、**2.32.4を旧sysrootで試し、必須新APIや必要backend依存が解けない場合に2.26.5を比較**する順を推奨する。ただしtrixie DSCのfull-feature Build-Dependsにはlibdecor≥0.1.1-2、PipeWire≥0.3.20、Wayland≥1.18等があるため、そのままのDebian package buildがBullseyeで成立するとは限らない。不要backendの正式なconfigure optionで調整し、host側新ライブラリを混入させない。Bookworm候補もsecurity/Sources indexを確認し、2.26.5の古いrevisionを無条件採用しない。

- 同じGCC10、同じglibc2.31、同じarm64 dependency rootでSDLだけ別prefixへ。
- build-time detectionがhost libraryへ漏れないようにする。
- ALSA、KMSDRM/GBM、Wayland/X11等は対象firmwareに必要なbackendを選ぶ。依存を減らすために必要なhandheld backendを消さない。
- libdecor等の追加必須依存を安易に新ディストリビューションから持ち込まない。選択されたbackendとDT_NEEDEDを再監査。
- 新SDL本体のABI・kernel/driver対応・controller挙動は実機で検証する。古sysrootでbuildできたことだけで適合とはしない。

### 局所互換案: 限界を明示した2.0.14対応

適用箇所は共通 `psx_sdl.h` のSDL2分岐と一つの共有実装TUに限定する。CからもC++からも同一stateを参照するようC linkageを使い、`SDL_VERSION_ATLEAST(2,0,18)` で切り替える。headerのstatic stateを複数TUに分散させない。

**Ticks64:** 共有lockを `SDL_AtomicLock` で取り、そのlockの内側で `SDL_GetTicks()` を取得。初回は64bit累積値をその32bit値で初期化し、以降は `uint32_t(now - previous)` を累積する。読み取り順序もlock内に置き、複数threadが古い値を後から確定する逆転を防ぐ。SDL初期化直後に開始し、SDL_Quit/再初期化時にはworker停止後に明示resetする。

- 元のSDL開始基準を保つのでSDL2 event timestampとの下位32bitの関係を維持できる。
- 49.7日以上まったく観測しない場合の丸ごとのwrap数は32bit値だけから復元不能。最初の呼出しがそれだけ遅れた場合も同様。完全なGetTicks64互換とは言わない。
- `SDL_GetPerformanceCounter()*1000/frequency` の絶対値をそのまま代用しない。SDL tick/eventのepochと異なる。
- 既存 `local_mouse_sdl.cpp` のfallbackはowner-thread専用で、共有thread用としてそのままコピーできない。event timestamp持上げ、overlay_capture、mainのtimeoutが同じ時刻基準を使うことを確認する。
- 最低テスト: 初回基準、連続値、`0xfffffff0 → 0x10` のwrap、重複値、同時呼出し、SDL lifecycle reset、event timestamp持上げ、timeout差分。多wrap欠落の限界を記録する。

**VSync:** SDL2.0.14では動的変更を実施したふりをしない。unsupportedを設定して `-1` を返し、fake successを返さない。対象profileでは初期化前から `PSX_VSYNC=0` とし、二箇所のSDL_CreateRendererがPRESENTVSYNCを要求しないこと、既存 `present_should_wall_pace()` が動くことを確認する。

- 現在 `main.cpp:20827` と `:2670` のrenderer flagsは `present_effective_swap_interval()` から決まる。VSync無効ならそのbitを付けない。
- 後からvsync有効化する設定はこのprofileでは拒否するか、renderer/textureを安全に作り直す別実装が必要。unsupportedを成功扱いして `g_present_vsync_disabled` を立てない。
- 既存250ms超presentのself-healはAPI成功に依存する。そもそも非vsync rendererで開始する方針と、wall-clock pacing/tearingという制約を記録する。

## 6. 再ビルド後の合格ゲート

1. 新ELFのmachine AArch64とinterpreterを確認。compile/link commandにtrixie rootがない。
2. `.gnu.version_r` から GLIBC≤2.31 / GLIBCXX≤3.4.28 / CXXABI≤1.3.12 を確認。`__isoc23_*`、`__libc_single_threaded@GLIBC_2.32`、GLIBC2.34 startup/pthread要求が残っていない。
3. 新sysrootで全DT_NEEDEDを再解決。個々のprovider version nodeを確認し、libcrypto消失、WebPとSDLの実SONAME、想定外newer libraryを確認。実際のlibc/libm/loaderは整合した組にする。
4. SHA256のportable/native同値、WebP画像decode、timing/wrap/thread、VSync無効時のwallpacerをテストする。
5. QEMU user smokeはload/基本処理の確認に限る。実機のGPU/音声/入力/kernel/performanceは未確認と分ける。
6. 対象handheld/firmwareを明示して最終loader pathとSDL backend、controller、audio、save/load、stock game behavior、速度を確認する。

この調査が完了したのは静的要求の特定、監査の訂正、package選定、最小変更案まで。古ABIビルドの成功とPortMaster実機対応は、これらのゲートを通した後に別途判定する。
