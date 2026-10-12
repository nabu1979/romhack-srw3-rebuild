# □戦闘演出skip: 媒体搬入と起動比較の到達点

2026-10-12 UTC。実ゲームの戦闘確認へ渡す前に、生成媒体と起動負担を切り分けた記録。製品搬入方式の採用ではない。

## 最新: 再配置後のTIM読取りを保留

[build-03の実行診断](shifted-runtime/REPORT_ja.md)は最初のmap前で未分類Readを実行前停止した。背景TIM10個の直後を4 B probeする位置と新helper先頭が一致するが、戻り分岐・caller継続の同等性は未確定。環境側の内容審査で残解析が中断し、同解析・後続実行は保留した。原入力101件は不変、native戦闘比較0回。以下は各工程時点の記録であり、新配置の採用成功を意味しない。

## 旧配置: 最初のmap前で棄却

[実ゲーム診断](runtime-diagnostic/REPORT_ja.md)で、Z_SMAP.BIN index2の原展開出力 `[801CB000,801F6180)` が旧helper `[801F6004,801F7004)` の先頭380 Bと重なることを特定した。書込み前に停止し、immutable code＋padding4032 Bは無傷、原入力98件不変。起動引渡し成功やheapからの除外だけでは、この固定writerの寿命は保証できなかった。

380 B後方への候補 `[801F6180,801F7180)` は既知展開と隣接し、旧／新各55件のモデル検査を通常／-Oで通過した。観測済みSPまで376 Bの距離は余裕の保証ではない。新配置の実行、native戦闘比較、製品搬入は未成立。旧媒体をそのまま戦闘検証へ進めない。

以下は起動比較の確定済み記録。後段の「次の有限確認」は当時の計画で、旧配置の棄却により新配置の限定確認が先行する。[失敗履歴](runtime-diagnostic/HISTORY_ja.md)も参照。

## 起動比較時点の判定

- [reduced-v2媒体](media/public/REPORT_reduced_ja.md)は、既存BOOT・既採用の導入／会話枠／title／cacheのbytes、既存file LBA、track、CUEを保持。元統合媒体から変更7 raw sectors。他246,248 sectorsを全件比較して一致。
- [起動比較](boot-guard/public/comparison-fixed/REPORT_ja.md)では、通常版とreduced-v2をそれぞれ自然起動し、元entry 8013C000の先頭命令前で同期停止。読込全body、core初期化、成功時だけの11 words公開、DMA完了、必要entry contextを確認した。原game bootstrap以後の正常動作とは別の証拠。
- 固定Redux interpreter／OpenBIOSのentry到達は、通常17.190343秒、full wrapper29.433473秒、reduced-v2 wrapper24.163975秒。33,868,800 Hzに基づくguest cycles換算であり実機時間ではない。host wallも別に保存。
- 全body CRCの178,472,986 cycles（約5.269540秒）は大きすぎるため、完全SHAを生成・監査へ置き、runtimeはexact read、header/helper CRC、全11元wordのearly／公開前gateへ絞った。非hook領域のbody破損をruntimeで網羅検出する保証は外している。
- それでも通常比+6.973632秒。このwrapperを製品搬入へ採用しない。既存機能を変えずcoreだけを試す使い捨て検証媒体として保持し、余計なBOOT再読込を避ける搬入方法は別の有限技術課題として比較する。

## 失敗と修正を含む証拠の読み方

1. [full／reduced-v1](boot-guard/public/README_ja.md)は当時のsourceと結果。v1は全body CRC除去後も元word不一致をfallbackにしていたため、破損元命令を実行し得る。採用しない。[v2](boot-guard/public/v2/README_ja.md)はhelper I/O前と公開前の両gate不一致を診断停止にし、正常target＋helper失敗のfallbackを保つ。自作9 runtime cases、28 model scenariosを通常／-Oで確認。
2. 初回baseline-01はobserver handleがGCで回収され、entry停止を逃して元bootstrapまで進んだ。中断し、測定成功から除外した。原媒体不変、使い捨てcardのみ。詳細はprivateに保持する。
3. [修正済みobserver](boot-guard/public/comparison-fixed/observe_boot.lua)はhandlesを明示保持。自作先頭store fixtureで、保持なし＋GCではstore実行、保持あり＋GCでは未実行停止という負／正対照を確認。新run baseline-02／reduced-v2-01だけを通常／軽量版比較に用いた。失敗runを再実行したように上書きしていない。
4. 古い媒体／v1／v2文書の「実game未起動」は各工程終了時の範囲。最新entry前測定は[CURRENT](boot-guard/public/comparison-fixed/CURRENT.md)へ接続する。旧「wrapper引渡し後参照0」は、wrapper code/control依存・実行0を意味する。解放後の同addressへの正当なgame data再利用まで禁止しない。

## 未実証と次の有限確認

native □入力から通常攻撃＋反撃1往復、4096 B ownerのCPU/DMA lifetime、実heap境界、helper／original callee／IRQのstack、RNG呼出しと結果、HP/EN／報酬／event／音声cleanup、1回commitとmap復帰はまだ実gameで未確認。既存host試作の合格をnativeの合格へ読み替えない。全scene、全BIOS、実機、任意snapshotの保証もない。

起動比較を閉じた後、現使い捨て媒体でcoldbootから既知の反撃確認promptまで有限到達し、そこで新規snapshotを取って○／□を同一入力状態から比較する。失敗した観測条件は原因を限定して直し、監視拡張自体を目的にしない。

## 再現と保管

- 自作source、集約JSON、hashと説明だけをrepoへ保存。原媒体／BIOS／raw RAM／snapshot／個別dynamic traceは含まない。詳細証拠はprivate作業領域に保持。
- 媒体synthetic testsは28件、通常／-O合格。`media/public/run_source_tests.py` によりrepo配置でも28件を両modeで確認した。凍結builderを変えず、同一hashのflatten済みsource位置を解決し、自作file fixtureだけを一時directoryに置く。最初の直接実行は作業用private directoryと旧source path不在で8 errorsとなったため、成功と数えずこの再現adapterで訂正した。実媒体builderは明示private入力と生成済みcore等が必要で、repoだけでは媒体の再生成やboot検証を完了できない。
- v2 modelは `boot-guard/public/v2` をimport pathにした unittest discoveryで27 test methods（fullとreducedのscenario群）を通常／-O両方で確認した。runtime fixtureは同版Redux/OpenBIOSとprivate出力先を必要とする。古いrunnerの既定相対pathは当時の作業配置を表す。
- 本資料は生成媒体とentry前測定のまとまり。最新の実game到達／戦闘結果が追加されるまで、native実装完了とは扱わない。
