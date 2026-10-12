# 最終反撃行の□入力接続: 限定runtime結果

2026-10-12 UTC。**保存済み「反撃開始」行で、○は従来演出、□単押しは一戦闘だけ省略するhost試作が成立した。** native実装ではない。対象はmenu11/row0/semantic0、identity mappingの既知counter promptだけ。

## 今回の実行

同じ原snapshotから4本を実行し、全て正常終了した。新規software、媒体変更、本人save変更、外部writeなし。

- ○通常: request/adapter/host書込み0。原演出を通り2,379 VSyncで外側戦闘callへ帰還。最終2 MiB RAMは前段の原版観測とも完全一致
- □単押し: frame30に受付、32でrelease。原確認routeを通り、request生成・consume・完了が各1回。986 VSyncで同じ帰還点へ戻った
- 持越し□保持: restore後、最初のprompt pollより前から保持。120回全てunarmed、受付0、host書込み0、計算/commit0
- □+上: frame30–31で同時保持。単独□guardが拒否し、既存のその他button/方向routeへ。120frameで受付0、host書込み0、計算/commit0

保持試験では最初のfresh入力以外のrepeat発火は観測されなかった。repeat式のhost model検査を、実CPUでのrepeat動作検証と混同しない。

## 入力と一回要求の接続

`8006A72C` entryで既存synthetic入力を消去前に記録する。eligible prompt内で□releasedを観測して初めてarmし、raw/mapped双方のfreshな□単独、synthetic=0の時だけ受ける。fresh判定は既存bankのedge/held/release-repeatを使う。

`8006A7AC` でhandlerローカルs0を `0080→00A0` とする1回のhost GPR変更だけを加えた。原pad bank、remap、synthetic共有fieldをlatchに転用していない。原の戻り `5002→5001` と、join `80011DFB` のhandler到達を実測。prompt epilogueが元s0–s3/SP/RAを復元した。

要求はepoch、prompt occurrence、元battleのstack prefixと結ぶ。正常menu閉鎖では保持し、同じanimation call/setupを通して `800D5660` で1回consumeする。無requestの○はadapter入口を素通りする。cancel・context/identity/epoch逸脱・restore/resetではclearする設計で、restore/reset中のactive adapterは古いhost stateを先に捨て、安全停止する。

□側は前段と同じ54原callee／42表示drain、144回のadapter GPR/PC変更、VM引数pointer3回を使う。これとは別に入力ローカルs0の1回が加わる。code・damage・rawHP・RNG・clockのhost書込み0。演出returnと最外returnでrequest/adapterがemptyだった。

## ○／□の比較

- 原計算command各1、producer各2、原commit各1、raw HP store各2。結果336/326、HP564/474で一致
- 8回のrandのcaller・順序・入力seed・戻値・出力seedが一致。演出setupの4drawも保持
- unit/pilot/raw robot/state連続7,656 Bは、演出return・commit前後・最終returnで一致。結果record、表示queue/counter、scenarioも最終一致
- 現在EN欄80/91は不変。pilot/stateなどの更新も領域として一致するが、全弾数・経験値・通貨fieldを今回新たに同定したわけではない
- map復帰以後の観測normal VM fetch430件とevent継続pointerが一致。全fetch variantのcoverageではない
- 音声管理36 B、command queue0、表示queue0、side cleanupが一致。全SPU・波形の比較ではない

全RAMは一致しない。演出入口前の4 B差はpad release field2 Bと□repeat counter2 B。最終差は31,263 Bで、前段candidateと比較した□側の追加差はrepeat counter2 Bだけだった。広い差分を保持し、無条件に安全とは扱わない。

時間由来srandは元仕様のまま。観測1301→618回、終端seed35847→34454。将来の戦闘まで同じseedを約束しない。前段で分類した台詞表示残留bit0x800の差も残す。seed補正や見かけのRAM一致を作る書込みは行っていない。

## 検査と未確認

実行前に既存fresh判定8 testsを通常/-Oで再確認し、実際のLua request contract18ケースとobserver compileを固定Reduxのhost-only実行で確認した（guest cycles0）。補助reviewは既存system Lua 5.4で23 lifecycle casesを実行したが、そのpackage出所は未確立であり、固定runtimeの合格根拠には使わない。具体library hashと実行harness全文は未保存。追加install/downloadやgame実行ではなく、以後このlibraryを使った追加実行は行わない。事前reviewで見つかったidentity変更後の破棄、return call/semantic binding、restore/resetのclear順はゲーム実行前に修正した。

保存観測validatorは通常/-O各17 tests合格。private入力なしは独立3 testsのみ合格、証拠test 1 classを明示skipし、実データ検証成功に数えない。

未確認: player側攻撃prompt、他menu/row/mapping、runtimeでのcancel/repress・restore/reset・2戦闘目の持越し、他の同時押し、特殊戦闘、実機native配置。これらの一部はhost modelが拒否/clearする設計を試しただけで、今回の4runに含めない。次のnative化へは進んでいない。

## 再生成

private入力のあるrecovery rootをBASEとして `python -B verify_square.py BASE`。`-O`でも同じ集約を生成する。証拠testsは `python -B [-O] -m unittest discover -s PUBLIC -p 'test_*.py' -v`。別配置の場合は環境変数 `SRW3_SQUARE_PRIVATE` を4runの親directoryへ設定する。

公開はmanifestの明示allowlistだけ。原snapshot/RAM/card、画像、個別入力・RNG・VM trace、動的stack列はprivateに保持し、公開は自作sourceと集約count/hash・最小境界値だけにする。
