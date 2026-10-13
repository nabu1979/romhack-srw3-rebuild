# 監視単体の切分けと停止checkpoint

2026-10-13。対象は前段のLua監視stack overflow。guest stack破損とは認定していない。

## 完了した有限検査

変更していない自作owner/glueへ、CH6の非稼働registerイベント30,000件を与えた。Lua5.4、承認済Redux buildにあるLuaJIT直接呼出し、同LuaJIT FFI呼出しでは例外を再現しなかった。debug深さはそれぞれ19/20/23で一定。各正例で30回summaryと7,726Bの停止JSONを保存した。Lua5.4のlua_gettopは各call後0。LuaJITでは現在lua_Stateを取得できず、同じC-stack保証はない。

最初のstandalone FFI幅型size_tは公式unsignedと異なっていた。歴史的結果を残し、unsigned修正版も30,000件・深さ23・summary30回・停止JSON保存まで完了した。これらはC++ CPU breakpoint dispatcherや実ゲーム履歴と同一ではない。driverだけinterpreted、別ロードのobserverはJIT可能という条件も維持する。

11,212件目の書込エラー、不正CH6 modeの負対照はtracebackと停止summaryを得た。単発の人工再入では例外が起きなかった。原停止を再現した証拠でも、製品監視の修正でもない。独立reviewは完了していない。

## 続く試験は停止

18:20:38 UTCに担当が『実Redux停止状態で公式wrapperを確認する試験を開始する』と報告した後、18:21:01 UTCに内容審査のエラーで終了した。18:21:25 UTCの読取確認では該当process・launch/result receiptは見つからず、実行を確認できない。開始発言を成功扱いしない。exactエラー、対象、担当、時刻はsafety-stop.jsonに保存。

この実wrapper試験の再試行・言換え・別担当/別経路への置換は行わない。stackoverflow解消に依存するlive adapter再試行も保留。エラーには汎用Daybreak案内があるが、今回を再開できる個別承認や解決保証ではない。

## 保存物

ここには安全停止前に完了した自作host fixture3本、集約値とhash、停止checkpointのみを保存。実embedded試験sourceは収録せず、再実行の手順も追加しない。元ゲーム/BIOS/媒体/RAM/register/detailed logは含めない。fixtureの既存private config等への依存は前資料の通りで、正本ファイルだけで元実行を再現できるとは主張しない。private原報告は変更せず残す。

[前段の累積MDEC修正と不完全停止記録](../mdec-epoch-replay/README.md)はmain acf127cで保存/全24本文読戻し済み。今回の未成立は、先に完了した固定damage一戦やsave/loadの成立を取り消さない。
