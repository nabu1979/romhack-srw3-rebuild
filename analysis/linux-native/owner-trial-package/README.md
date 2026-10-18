# 個人用 ARM64 起動試作の梱包

2026-10-18。本人がまずPortMaster形式で試し、動かない端末/CFWを個別調整する方針に合わせた限定試作。公開配布・公式収録は行わない。

UI統合版の変換済みゲームコードを含むnative実行ファイルはprivate作業領域だけに置く。このディレクトリにはゲームコード、ELF、CHD、元BOOT、BIOS、ZIPを置かない。既存第三者ライセンスは同梱する。新たな第三者利用許諾は付与しない。

## 内容と未完成

- Linux aarch64 native runtime、SDL2等5依存ライブラリ、初回CHD指定、PortMaster起動script、保存領域、既存notice。
- 初回に指定UI統合CHDのsize/SHA256を照合。`srw3/gamedata`に1つだけ置いて起動できる。
- 初期表示は全画面。十字キー/左stickで方向、SDL標準の右face=○、下=×、左=□、上=△。既存input/settingsは書き換えない。
- SFC仕様の全キャラ/機体/武器/戦闘への反映と、□による当該戦闘のアニメーション省略はこの限定版に未搭載。完成調整版とは呼ばない。
- runtimeは既存静的変換＋未変換領域のinterpreter fallback。完全AOTと主張しない。端末compilerは不要、overlay自動compileは無効。
- glibc2.29以上とARM64 loader、端末側SDL描画/音声backendが必要。実機の画面・音・入力・性能は未確認。全端末事前検証を完成条件にしない。

## 実行ファイルの限定変更

既存mainから診断TCP server初期化とhost sampler開始の2呼出だけを除き、原mainや他objectは変更せずprivateへrelinkした。debug情報のみstripし、runtime symbolは保持した。既存検証版の戦闘・保存再開結果と、この変更後binaryの300秒起動smokeを分けて記録する。後者は画面検証ではなく、300秒稼働、診断port待受なし、試験終了のSIGTERM後exit0を確認したもの。

## 梱包検証

ZIPの全ファイルを再読込しSHA256・CRC一致。CHD、元BOOT、save、選択済み絶対CHD path、生成されたsettings/inputは含めない。OpenBIOSは承認済みruntimeの第三者componentとしてlicense付きでprivate bundleへ含める。ZIP自体はGitHubへ保存しない。

成果の保存や梱包で開発を止めず、SFC接続とvisual skipを引き続き実装する。
