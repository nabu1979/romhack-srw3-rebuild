# □戦闘省略: 通常1往復の境界・consumer試作

2026-10-12 UTC。SLPS-02530、原EXE SHA256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`、既存Redux build396/OpenBIOS。

## 結果

**通常の攻撃＋反撃1往復では、結果計算を終えた後、原HP/EN表示consumerを短い順序で通し、原cleanup・map復帰・実HP確定へ戻す限定候補が成立した。** 原版2,379 VSyncに対し候補986 VSync、同じ外側戦闘callの帰還まで1,393 VSync少なかった。実機秒数や全戦闘の短縮率ではない。setupの約494 VSyncとmap再構成は残している。

同じ開始snapshot・同じ○入力による比較であり、**□入力への接続、native常設実装、特殊戦闘は未実装・未検証**。ゲーム終了state全体の同一性や全音声engineの合格にはしない。

- 原計算command1回、producer2回、原commit command1回、実HP store2回。結果は336/326、raw HPは900→564／800→474
- 原enqueueにより表示result `+4`を消費。HP表示減算は21回ずつ、3種類の表示queueとcounterを正規に清算。`+2`やraw HPをhostから書いていない
- 8回のrandはcaller・順序・入力seed・戻値・出力seedが全て一致。計算4回、演出setup4回。後者も飛ばしていない
- 原map復帰call以降に観測したnormal VM fetch430件の列、event継続pointer、外側return、stack深さと使用中return stackが一致。D-return用の別fetchは未hookなので全VM command coverageとは呼ばない
- unit/pilot/raw robot/stateの連続7,656 Bは演出return・commit前後・最終returnの全4境界で一致。結果record16 B、表示queue/counter/limit12 B、scenario block12,664 Bも終端一致
- 音声管理slot36 B、音声command queue0、battle/graphics callback解除を確認。全SPU・波形・聴感一致までは測っていない

## 旧報告のcall境界を訂正

`battle-skip/initial-inspection` は `80011E61→8001385E` を「演出を含むcall候補」としたが、call幅と保存stackを合わせると次の区別が正しい。

1. `80011E5C`: opcode06、operand `80011E5D` のsigned32相対offset25999から `800183EC` へcall。返先は `80011E61`。こちらが演出root
2. `80011E61`: opcode05、operand `80011E62` のsigned16相対offset6652から `8001385E` へcall。返先は `80011E64`。こちらは演出後のmap再構成

後者全体は省略していない。調査途中に推測したE5Eをcallsiteとして採用しない。2種類のcallの前後方向、符号、operand基準、幅・不正入力をhost testで確認した。

## 狭い境界と元処理の所有

`80018406` の70/1Aで4つの演出選択randが完了する。今回の原版はframe216。その後setupを保ち、`8001845E` の70/05だけを今回の対象とした。

70/05 handler `800D5638` はsignalと16要素tableを初期化し、loaded攻撃scriptへ無条件callする。既存skip/quick-mode枝は見つからなかった。候補はその初期化を実行し、VM stackをpushする前の `800D5660` から以下の原calleeを順に呼んだ。

1. `800D700C` (70/0E): 元loaded scriptの引数からHP/EN回数を設定
2. `800D716C` (70/13): 元の側・phase切替
3. `80064694`、`8006450C`、`80064578`: 攻撃側EN、被攻撃側EN、HPの元enqueue
4. `800D0B98`: HP/両ENの3queueが全0まで進める
5. `800D7B60` (70/20): task/queue/counter終了と元flagsに基づく反撃選択
6. 第2側にも同じ所有契約を適用し、元70/0F `80018460` へ戻る

今回はflags3/2の通常・両者生存、回数1/1に限定してguardした。側を固定値で書かず、70/20の戻り500B／5001とside遷移を検査。EN表示量0でも元enqueueの完了counter遷移を省略しなかった。

最終70/0F `800D7038`、map再構成 `8001385E`、89/05の実state確定 `800957A8`、後続処理を原VMで実行し、最外battle callの返先 `800173B1` の最初のfetchで停止した。commit直後を終了点にしていない。

## prototypeの性質と試行数

新しい機械語領域は使わず、hostが原calleeへPC/RAを向ける可逆の局所試作。54原callee呼出、表示drain42回。host書込みはGPR89回、PC55回、VM引数pointer3回のみ。code・damage・rawHP・RNG・clockへのhost書込み0。各calleeの保存register、最終32GPRとHI/LOの復元を照合した。native実装と呼ばない。

実行は3本。原版1本、adapter開始前のguardで失敗した1本、修正candidate1本。失敗は70 subhandlerの返先をVM直帰と誤認したもので、host書込0のまま中断した。正しい返先はsubdispatcher `800D4708`。修正版はそこを経由し原stack復元を通す。失敗生ログとsourceも保持した。

修正版ではcallback例外を記録して終了する処理を追加。実行後、同じ固定Reduxのhost-only試験4件で成功・例外・assertion・inactiveを検査し、guest cyclesは0→0だった。元observerと各candidate source/configは実行hashと照合した凍結copyを保持した。PCによるcallee入口への移動は対象先のentry breakpointを必ず再発火させるわけではないため、call数はhost dispatch、実store、callee returnの組合せで確認した。

## 時間由来reseedと残るRAM差

元gameはcounter由来値でBIOS srandを繰り返す。戦闘前promptで無入力のframe0–29にも引数33468→33497が進む。入力を待つ時間だけでも次のseedが変わる元仕様である。

今回の当該戦闘8drawは同じだが、演出時間を短縮した候補ではsrand観測1301→618回、終端seed35847→34454となる。seed差1393は停止VSync差と一致する。元のcounter/reseedは改変せず、空rand、seed補正、新streamは追加していない。将来の戦闘まで同じ乱数になるとは主張しない。srand entryと次に観測したseedのchainは照合したが、全seed writerと各srand直後を直接hookした完全journalではない。

全2 MiB RAM差は演出return94,559 B、commit前31,056 B、commit後31,040 B、最終31,261 B。差を除外して「全て安全」とは扱わない。特に `80156CB8` の0x800差は次の限定根拠を確認した。

- 通常台詞表示後のwriter `800D40D8`／`800D42E4` が立て、battle描画 `800D0020` が読む
- 元70/0Fはbitを残すが、描画callbackは両版とも解除
- 次battle初期化 `800CC324` がclear

原版0x1824／候補0x1024は、今回では台詞表示の残留stateという説明がつく。RAM一致のためだけにbitを立てていない。全間接consumerの網羅や全scene安全性の証明ではない。

## 音声・報酬などの検証範囲

元70/0Fのsound calleeと、管理領域 `80156A10..80156A34` (36 B) を照合した。候補は使用中sequenceを1件停止・closeし、対象bankを1件解放する元callee経路。残りの未使用slotはskipし、元の保持対象bankを保つ。cleanup中の変化5 Bと、cleanup後・最終の原版同値を確認した。原版cleanup直前の全RAMは取得しておらず、瞬間の全handle使用量やSPU波形は未比較。

persistent領域のbyte比較にはpilot変化、unit action flag、state更新を含む。raw robotの現在EN欄は80/91で両版不変、raw HP以外の全row byteも一致。経験値・気力・弾数・通貨の全field名称と全writerを今回新たに同定したわけではないため、領域一致を個々の全副作用監査と呼ばない。撃墜なしの1例なので撃墜報酬の成立は未検証。後段89/0Bはこの版でnoopであり報酬handlerと誤称しない。

## 次に必要なもの

1. □決定の限定入力接続と、押下・保持・同時押し優先順の検査。今回は通常○のまま
2. host PC/GPRを使わないnative配置・ABI・容量・lifetime設計
3. 未分類RAM差と音声実出力を含む独立review。通常1往復の結果を全戦闘へ拡張しない
4. 反撃不能、miss、撃墜、吸収等は別fixture。今回追加しない

## 再検査・公開範囲

Python標準libraryのみ。private入力があるrecovery rootをBASEとして、`inspect_boundary.py BASE`、`summarize_original.py BASE`、`compare_candidate.py BASE`、`inspect_cleanup.py BASE` で集約を再生成できる。`-B` と通常／`-O` の両方でtestする。private traceの場所は環境変数 `SRW3_BOUNDARY_PRIVATE` で指定できる。入力が無い場合、証拠test 2 classは明示skipとなり、独立decoder test6件だけを実行する。skipを実データ検証合格に数えない。

host testsはprivate証拠ありで通常/`-O`各30件合格。private無しは独立6件合格・証拠test 2 classを明示skip。callback試験4件は別のhost-only実行である。

公開候補はmanifestの明示allowlistだけ。集約にはhash/count/最小境界値だけを含め、個々のrng call列やper-frame traceはprivateに保持。原ゲーム/BIOS、snapshot、RAM、画像、card、decompile、機械語dumpは公開しない。この観測中の外部writeはなく、原媒体・本人saveは不変。検証時の凍結sourceと、後続のrepo保存確認は別に記録する。
