# PortMaster移植の設計・検証計画

2026-10-18。最終目標は複数のPortMaster対応Linux携帯機。x86-64検証は中間基盤として継続する。x86-64の第1話・戦闘・保存/再開とGL-free表示経路を実行済み。aarch64は生成Cのobject化までで、携帯機実行は未確認。

## 入力・実行・配布の分離

- 主入力は受入れ済みUI統合CHD。原版は比較用。両者のEXE・seed・overlay・cacheを混在させない。
- 開発機でゲーム本体と既知overlayをaarch64へ事前buildする案を第一候補とする。ゲームデータ・変換済みゲームコードの配布可否は別途判断し、repoに含めない。
- 利用者のcompiler環境構築は不要。上流の「compiler installed不要」は同梱TinyCCによる自動compileも含む。同梱自動処理は除外せず、ARM対応、初回遅延、容量、書込み権限、同梱依存/licenseを評価して採否を決める。
- 未変換interpreterの実行量・PC/overlay範囲・速度を計測し、AOTと区別する。fallbackの存在を隠して完全nativeとは呼ばない。

## 固定版で見えた技術障壁

対象psxrecomp: `53a057f548cd1f93f1b4d8300caaeded72f4160d`。

1. **描画:** gpu_gl_renderer.cはdesktop GLSL 330を使い、main.cppはcore 3.3 contextを要求。PortMasterのGLES2環境でそのまま成立するとは言えない。runtime.cmakeはGL rendererを無条件にsourceへ含め、GLライブラリを探索・linkするため、設定をsoftwareにするだけではELFのGL依存を除去できない。
2. **最小構成案:** SDL2、Vulkan OFF、追加launcher UI OFFでsoftware GPUのSDL表示を先に試す。必要ならOpenGL backendをbuild時に外すoptionと同じ公開APIを持つstubを実装し、GL header/link依存を完全に切り離す。SDL_RendererのGLES2/KMSDRM経路とsoftware GPUの実機性能は未検証。
3. **ARM ABI:** overlay_toolchain/compile_overlays.pyはx64/arm64/x86を区別するが32bit ARMはunknownとなる。ARM32は独立した対応作業・検証が必要。クロスbuildでhostのplatform.machine()がcache ABIに混ざらないこと、runtime側ABIとの一致を確認する。
4. **ARM向けrelease工具:** tools/release_stage.pyはLinux Python配布URLとmusl header準備のARCHをx86_64固定にしている。上流release梱包をそのままaarch64へ流用しない。TinyCC自動処理案を選ぶ場合、ARM向けPython/TCC/libtcc1.a/libc headersの版・ABI・権利を揃える。runtime/src/psx_fiber.cのuintptr_t上位32bit結合もARM32では未定義動作候補で、別検証を要する。
5. **設定・保存:** settings.tomlはexe隣接を基準とし、memcard_dirはgame root相対で扱われる経路がある。XDG変数だけで保存先変更が完了すると仮定しない。読み書きする全パスを実測し、更新で本人saveを失わせない。
6. **ライセンス:** PolyForm Noncommercialと上流provenance議論は継続確認。PortMaster形式での本人利用と、公開カタログ登録・第三者配布の可否は別。

## 配布レイアウト候補

PortMaster形式の起動scriptと `srw3/` フォルダを用意し、CPU別binaryと `libs.aarch64/` を区別する。

- `gamedata/`: 本人が用意するデータ。既存原本はコピー元として保持。
- `conf/`: ユーザー設定。既定値は初回のみコピーし、更新で上書きしない。
- `saves/`: memory card等。通常更新の置換対象から除外する。
- `cache/`: 入力hash/CPU ABI/runtime-codegen版で分離。失効と削除はsaveに影響させない。
- `logs/`: 起動失敗と未対応経路を記録。共有時はゲーム生データや個人情報を含めない。
- `licenses/`: 必要なライセンス。上流のroot認識条件も確認する。

起動scriptはPortMaster control.txt、CFW別module、get_controls、SDL_GAMECONTROLLERCONFIGを使い、必要な終了処理を行う。現行port.json v4形式を確認し、最初のarchは検証後のaarch64だけとする。ARM32や全CFW対応を未検証のまま宣言しない。実際のlauncherはruntime成立後に作り、架空の実行pathを配布しない。

## 実装順と受入れ

| 順序 | 作業 | 合格の根拠 |
|---|---|---|
| 1 | x86-64上でUI入力boot・第1話操作/戦闘/save/load | 実行ログ、画像、状態、入力hash、fallback量 |
| 2 | 描画backendを携帯機最小構成へ分離 | GL非搭載環境でlink/起動、描画回帰、音声、依存一覧 |
| 3 | aarch64 cross build | ELF machine、ABI、動的依存、overlay ABIの一致 |
| 4 | PortMaster launcher/初回data指定 | 開発環境なし、メニュー起動、欠落/不正hash時の案内 |
| 5 | 携帯機受入れ | 十字/ボタン/アナログ有無、保持/連打、□skip、音声、frame time、peak RSS |
| 6 | save/settings更新保持 | 新規保存→再起動→更新→load、設定移行失敗時の旧版復帰 |
| 7 | 複数端末/CFW・ARM32評価 | 端末/SoC/OS/CFW/画面/API/RAM/到達範囲を個別記録 |

画面は4:3を基本に非等比拡大を避け、低解像度で日本語・メニュー・選択位置を確認する。起動・保存・終了までpadだけで操作できることを受入れ条件に含める。クロスbuild成功だけで携帯機動作の合格としない。

## 根拠

- https://portmaster.games/porting.html
- https://portmaster.games/packaging.html
- https://github.com/RetroPortingToolKit/psxrecomp/blob/53a057f548cd1f93f1b4d8300caaeded72f4160d/docs/EXECUTION_MODEL.md
- 同pin runtime/runtime.cmake、runtime/src/gpu_gl_renderer.c、main.cpp、config_loader.cpp、overlay_toolchain/compile_overlays.py。

2026-10-18、本人の明示承認を受け、固定版psxrecompの私的build/runを開始した。UI統合BIN復元・本体C生成までの実測は `X86_RECOMPILE_20261018.md` を参照。過去の安全停止した解析は再開しない。

公開カタログ収録は本人用PortMaster形式ZIPの成立とは別gateとする。公式packagingのtesting-n-devと、AmberELEC/dArkOS/muOS/ROCKNIX/Knulli、640×480/高解像度等のテスト条件を収録申請時に再確認する。ROM/BIOSを分離しても、生成C・native overlay cacheの出自/配布可否の検討は残る。


## 2026-10-18 実装・クロスコンパイルの実測更新

- OpenGL backendの分離を実装した。`software-only-port/` にpatch・189 ABI symbol監査・契約テスト・実行記録を保存。x86-64 ELFの直接GL依存を除去し、SDL dummy driverで通常frontend経由のタイトル、STARTメニュー、memory cardからのcold continue、第1話unit menuを確認した。実機KMSDRM/GLES表示・音声・pad・GL-free戦闘回帰は未確認。
- 公式Debian cross packagesを隔離展開し、GCC14.2.0-19cross1、明示sysrootでUI統合版の生成C全284ファイルをAArch64 RELへコンパイルした。生成コード/objectはprivate保管し、repoにはスクリプトとhash/サイズ記録だけを保存した。
- SFC core、prepared input、skip request、GL stubの4実装もAArch64 RELを確認。SFC core testのAArch64 PIEリンクは成功したが実行していない。ゲームのSFC仕様統合・skip本体が完成した意味ではない。
- test PIEにはGLIBC_2.34/GLIBCXX_3.4.32要求があり、古いCFWへこのまま配布しない。Debian13 cross環境はコンパイル互換性の検査用。PortMaster対象ABIのsysrootを別途選定し、最終ELFのversion needsと依存closureを監査する。
- 次の技術gateはruntime全体のaarch64リンク、target sysroot/SDL2依存、overlay compiler/cache ABI、実機表示・入力・保存保持。クロスobject成功を端末動作成功と混同しない。

実測: `aarch64-game-objects-validation.json`、`aarch64-module-validation.json`。初回prepared-input compileでinclude path不足が出たため、sfc-core header pathを明示して再実行し成功した。ゲームデータの変更はない。

## 2026-10-18 ARM64 runtimeリンク到達

Debian公式依存をSHA256検証・隔離展開し、UI生成CとOpenBIOS・runtime全体のARM64リンクに成功。ELF64 AArch64 PIE、154,179,136 bytes、SHA256 `e3b13dca2172f9c5412db275acd0b927406a4e342fe6ae51f555d3be945d479a`。直接GL dependency/undefined GL symbolなし。readelfだけで47共有依存closureを解決した。ARM実行はこの時点では未確認。

`aarch64-runtime-validation.json` と `arm64-runtime-packages.lock.json` に構成を保存した。現在のELFはGLIBC_2.38を要求し、古いCFW向け配布基盤ではない。SDL2 multiarch header不足と、隔離sysrootのlibc/libm linker script絶対参照を修正した。runtime-rootをsysrootとし、内部lib→usr/lib、target library優先探索を使用。ホストOSの設定は変えていない。

x86 GL-free版の追加回帰では、コピーした開発savestateから敵attack/counterを実行し、GM HP900→564、敵800→474、次敵promptとGM HP保持を確認。`software-only-port/battle-regression.json`。これは限定的な開発state回帰で、実機音声/表示や全戦闘状態一致は未検証。

## 2026-10-18 ARM64実行の限定確認

公式Debian QEMU10.0.13のuser-modeでARM64試作を実行し、cold boot→タイトル→コンティニュー→第1話マップ→移動/精神/能力menuまで確認した。x86試作で作ったmemory cardのコピーだけを使用し、emulator savestateは0件。card1 SHA256 `268a30d7ff695634036b866df0ee2328acf8e7fb68004945dfd0e717ce89228c` は前後一致。QEMUは開発検証用で、PortMaster成果物にPS1エミュレータを包んだものではない。物理ARM機・実表示/音声/pad・速度は未検証。

`aarch64-cold-continue-validation.json` に画像hashとfallback countersを記録。ARM64上の独立core2,692,072、prepared-input312,763、skip393,273検査およびGL stub170exportsもPASS（`aarch64-independent-tests.json`）。ゲーム仕様へはまだ接続していない。

最初の`--help`呼出しはusage表示ではなく通常起動に入り、30秒の試験timeoutで終了124だった。続く明示game/disc/SDL dummy設定で上記cold continueを確認。終了はdebug quitがbusy応答を返した後process0となった。成功の範囲を、実機動作や全戦闘/保存確認へ拡張しない。

## 2026-10-18 ARM64戦闘往復の限定回帰

同一のコピー済み開発savestateから、QEMU user-modeでARM64版の敵攻撃・反撃・マップ復帰・次敵promptを確認した。GM HP900→564、敵800→474、次promptでGM564保持。x86 GL-free版の観測値と一致し、process exit0。`aarch64-battle-validation.json` に条件・画像hash・fallbackを保存。実機性能、実audio/pad、全state一致、campaign網羅は未確認。SFC仕様・skipは未接続。

静的な原版/UI比較も、2組の機体・pilot・weaponについて次の異なるpointerまでの6物理区間が一致した（`ui-storage-interval-comparison.json`）。robot mountとpilot skillの終端は各区間内。これは完全な意味recordや外部growth・live associationの同一性証明ではなく、UI mappingのfail-closedは維持する。
