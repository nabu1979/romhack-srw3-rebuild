# GPU FIFO残量の読取APIと有限検証

2026-10-13。前段の[単体媒体の有限実行](../native-gate/README.md)で停止したGPU→RAM DMAを、転送前に判定するための検証環境修正。

## 結論

公式PCSX-Reduxの同一commitに、未読FIFOのbyte数だけを返すAPIを3ファイル・6行追加した。元396、同じsource/toolchainの無変更control、getter版の3者で、自作26条件の結果が一致した。getter版では残量0/8/16/18/20 Bを直接観測し、同一停止点で64回読んでもguest状態を変えず、その後の読出し語順と残量も保持した。

この単位は**ゲーム実行0、ゲームobserver変更0、媒体変更0**。前段の一戦未到達という結果を上書きしない。原ソフトの転送自体が実行不能だったのではなく、監視側が安全な転送範囲を判定する情報を得られなかった問題に対応した。

## 最小変更と由来

- 公式source: [grumpycoders/pcsx-redux](https://github.com/grumpycoders/pcsx-redux/tree/9272f4405b38affe1cf0a866691f43e628cb4a99)
- 固定commit: `9272f4405b38affe1cf0a866691f43e628cb4a99`
- [変更patch](build/getter-only.patch): `gpu.h`、`pcsxlua.cc`、`pcsxffi.lua`の6行追加だけ。GPU命令、DMA、FIFO read/reset、ゲーム処理は変更しない。
- `PCSX.GPU.getReadFifoSize()` → C++ getter → `Fifo::size()` → `m_size`の読取。Luaへはuint64_tからnumberへ変換する。利用側は有限整数・整列・要求長を検査し、API欠落/例外を0とみなさない。
- [build契約とhash](build/README.md)、[集約manifest](build/build-manifest.json)。元AppImage/AppRun/OpenBIOSは保持。新buildは元396と同一binaryではない。

## 転送範囲の条件

固定sourceのGPU→RAM経路は、要求word数Wに対してFIFO全残量Fを参照し、読出し後の不足分を埋める。Fが要求を越える場合を、単にBCRの要求長だけから安全と判定できない。

有限gateではCH2開始前のSW、CHCR `01000200`、有効DPCR、正のW、整数計算範囲、MADR domain/4byte整列、2 MiB内の連続区間を確認する。同じcallback内で2回取得したFが一致し、`F % 4 == 0`かつ`0 <= F <= 4*W`の場合だけ、全区間`[A,A+4*W)`とowner/carrierの非重複を検査して通す。境界を跨ぐhost pointer書込をRAM mirrorの剰余で正当化しない。

GPUSTATの非空bitだけでは不足する。自作F8とF20はlive GPUSTATが同じだった。既存memory-file APIから読むGPUSTAT shadowと、guest LWで得たlive statusも混同しない。

今回のgateは**自作fixtureのSW専用**で、ゲームobserverに組み込まれていない。未知状態を許可する例外や、FIFOをdrain/resetして観測する処理はない。

## 検証結果

- 公開sourceだけのhost gate: 49条件、通常Pythonと`-O`で一致。
- 各binaryのFIFO/readback: 26条件。F0/8/16の許可例は全RAM/VRAMと転送16 Bを照合。owner直前/直後・RAM終端を含む。
- F18/F20、owner左右/包含/内部、carrier、count 0/overflow、MADR不正/非整列、RAM wrap、無効hook等はSW前停止。PC/cycles/CHCR/全RAMが進まないことを確認。危険なDMAの実行は0。
- 不明/例外/古い値/不一致Fは人工faultとして明示。原版/controlのFは自作setup由来で、native getter観測ではない。
- getter版は64連続呼出し前後の全GPR/CP0/PC/cycles/RAM/VRAM、guest LWによるlive GPUSTATが不変。後続GP0の全語順と毎read残量、空FIFOのfillを確認。
- 3者の自作MIPS、guest状態、全RAM/VRAM、後続GP0語列が一致。元396/controlの16種、getterの18種の証拠改変を独立verifierが拒否。
- 旧6 APIも3者で再採取。35,136 data callbacks、2,496 Exec callbacks、144非重複アクセスと転送前停止/転送後callbackの違いを維持。18種の改変証拠を拒否。
- 未変更observerのinstallは24 hooks/5 listeners、GC後も有効。guest命令実行0、全register/RAM不変、reset停止を確認。
- 既存保護1,411ファイルは各群の前後で不変。

根拠は[集約結果](validation.json)、[fixture集約](fixtures/publication-summary.json)、自作sourceに分ける。詳細の全RAM/VRAM、カード、実行ログ、絶対path付きhash台帳はprivate作業領域に保持し、repoには転載しない。

## 失敗経緯と限界

最初のbuildはLuaJIT引数の引用、次は4並列compilerの強制終了で停止した。前者は自作recipeの引数修正、後者は同じsource/flagsの2並列再試行で解消した。原sourceへ別修正は加えていない。

自作MADR負例の初版は、書込値がhardware registerで24bitに丸められるため通常RAMになっていた。独立safety fuseがSW前で停止し、validatorが不成立を検出した。hardwareに残る範囲外値で作り直した最終26件を採用し、失敗記録もprivateに保持した。

全GPU命令・全DMA・実機・ゲーム全編の保証ではない。反復読取は同期した停止点での有限検証であり、別threadや状態loadを跨ぐ観測値の再利用は認めない。

## 次の一戦再試行条件

1. 元observerのCH2読戻し拒否の1枝だけへ上記条件を接続し、既存CPU/他DMA監視、owner/carrier寿命、全byte checkpointを保持して正負testsを再実行する。
2. 固定hashの単体診断媒体、新getter binary、元controller入力、使い捨てcardでcoldboot。ゲームRAM/registerや計算結果を注入しない。未知アクセス/他の未対応DMAは即停止する。
3. 前回停止点通過と、live能力計算・表示・単一commit・資源・map復帰を別々に判定する。通過だけを一戦成立にせず、新たな停止を別解析の無期限拡張理由にしない。

元1652 B内への圧縮を継続する条件ではない。前段でBOOT+1 sectorとheap832 Bの明示予約・起動copyへ既に移っており、今回の修正はその所有監視を可能にするもの。

## 再現入口

[入力条件と公開/非公開の境界](fixtures/publication-inputs.md)を参照。`fixtures/run_host_tests.py`は同じdirectoryのLua2本だけで実行できる。native fixtureは保存済みworkspaceの配置、固定OpenBIOS/build、保護manifestを必要とする。repoだけでゲームや元binaryを復元・取得する処理は含めない。
