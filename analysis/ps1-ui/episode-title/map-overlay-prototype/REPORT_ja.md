# 第1話・マップ上タイトルの最小試作

## 結果

同じ正規経路の run03 スナップショットから原版と8バイト変更版を1回ずつ実行。変更版では独立した全面タイトル背景を出さず、マップ上に「Scenario: 1 / THE OMEN / 第1話 / 暗雲」を表示できた。専用タイトル音声の enqueue だけが消え、元のタイトルjob、signal handshake、後始末、VM復帰、配置、開始イベントが進むことを確認した。

これは RAM 注入による第1話の境界実証。ネイティブディスク版や全話の完了ではない。

## 変更は1案・3か所

- 80010C77: 3バイトの既存相対branchで、この場所の81/12背景ロードだけを飛ばす。VMの長さ、次命令、stackを保持。
- 80010C7C: map off引数を1にし、801503D8 bit0を保持。
- 800A5C08: 専用タイトル音声handler内の共有queue呼び出しJALのみNOP化。delay slot、stack復元、VM戻り値6001を残す。
- CPU PC/GPR変更、GPU直接書き換え、入力原本・既存配布物の変更なし。

入口では背景overlay0/1が無効であることを必須条件にした。既存の固定領域cleanupも残した。候補を増やす試行や冷間起動の連続試行は行っていない。

## 比較結果

- 両方とも map loader 1回、タイトルjob handler 1回、専用音声handler 1回、元VM復帰1回。
- 候補では音声command 0D017001が0回、原版は1回。その1個を除く全14commandの順序は一致。
- BGM sequence play / volume は両方2回。共有queue idle predicateも正常に成立。音声波形・可聴出力自体の比較ではない。
- タイトルjobの観測した95個のunique node列と、signal14→15→cleanup4→0の順序が一致。
- 生成配置16件＋既存配置9件のslot、書込み値、引数PC、前値が全件一致。各書込みはJAL delay slotのため、callee入口で反映後の値を照合。
- 開始イベント call80010CC8→8001710F、return80010CCDを維持。
- 8019141C..8019C000の44,004バイトは、イベント呼出・復帰・map loop setup・最終の4地点で両版完全一致。
- 8019C000..8019C1FFのmap palette512バイトは背景入口・タイトル中全標本・復帰・最終で完全一致。
- イベント復帰時の画面pixelも完全一致。
- 最初の84/00 setup handler（引数PC80010D03）＋1VSyncで停止。これはcursor/scroll setupであり、正確な入力許可flagやその後の操作を検証したという意味ではない。

原版終了3244F、候補3084F。時間差があるため全RAM・描画scratch・最終pixelの完全一致は要求していない。最終フレームのマップが画面の一部にある状態は原版でも見られた。

## 表示時間について

変更版のtitle開始から+240Fと+270Fの実画像は、全文が明るく、移動中の余剰字形がない状態だった。この標本間隔は30F（60Hz換算で約0.5秒）である。+210Fには移動中の余剰字形が残り、+300Fではfadeで文字が暗くなり、+330Fではほぼ消えている。

signal14は最初の全文可視時刻ではない。signal14からcleanup開始までが原版84F／候補2Fという測定値を、実際の読取可能時間とは扱わない。正確な出現・消失フレームと十分な読みやすさはこの30F間隔の画像だけでは断定できない。追加待ち時間は入れていない。

## 検証と再現

`analyze_prototype.py` が入力before/after hash、実行されたobserver/runnerとの同一性、イベント順序、音声・配置・palette・比較RAMをfail-closedで検証する。`test_prototype.py` は通常/最適化Pythonで実データ正例と変造負例を検証した。private入力がない公開環境では実データ試験は明示的skipとなる。

公開対象はこの報告、自己作成コード、hashと最小限のdecoded factsだけ。原版bytes、snapshot、RAM、画面はprivate側に保持。配置のpost-storeログはpayloadのkindがemit名を上書きするため、gpr fieldが前値記録、actual fieldが反映後記録であり、件数を二重計上しない。

## 次のネイティブ統合案（未実行）

1. 既存のopening＋frames統合版buildをread-only入力に固定し、EXE・BIN・CUE・SCEのhashを記録。
2. 新しいprivate outputへコピーし、上記3か所の元bytes確認後に8バイトだけをEXEへ反映。既存のraw-sectorパッチhelperでEXEに対応するsectorと必要な整合性情報を更新。元版・既存統合版は上書きしない。
3. ディスクから再抽出したEXEが候補EXEと完全一致し、SCE・非対象ファイル・既存opening/frame変更が不変であることを機械検証。
4. 承認済みRedux＋同梱OpenBIOSの自然cold bootを1回だけ行い、RAM注入・PC/GPR編集なしのread-only observerで自然ロードと同じ第1話境界を確認。
5. 今回のtitle表示・voice除去・25配置・イベント復帰に加え、既存opening/frame機能の観測点を引き続き確認。異常があれば既存候補を保持して停止し、勝手に別案へ進まない。

81/1F内の音声JAL変更は全selectorへ作用する。今回の実行範囲は第1話のみであり、別話・skip/cancel・save/load・実機の互換性は未検証。CHD/ZIP作成や配布image uploadはこの試作に含まない。
