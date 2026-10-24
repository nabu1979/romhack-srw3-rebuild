# CHD単体skip実装の再開

2026-10-24。APK/PortMasterの成果を保持し、CHD単体の実装を進める。現時点で新しいnative版の完成・動作成功を意味しない。

## 方式と最初の実装境界

元89/04計算→D0/02の既存無演出分岐→元共有後処理・撤退会話→表示制御→元89/05結果確定を利用する。host監査用の有限B9状態機械をそのまま移植しない。89/09全体の再実行によるbookkeeping二重適用はしない。

最初にresidentコード・状態・読込領域を確定する。旧4KiB高RAM案は資産読取とstackの競合が未解決で再採用しない。既存UI所有領域と固定copyは保持する。heap予約だけで固定writerを排除できたとはしない。元表示部品の寿命、metadata/pool復元、後続window背景packet再初期化も設計対象。

## 必要最小限の完了確認

1. 配置・loaderの境界、既存UI保持、生成媒体の構造・整合。
2. 原計算・結果確定各1回、通常○と□の元結果・資源比較。
3. 通常攻撃・移動後攻撃・敵側反応、連続skipと通常戦闘を挟む継続。
4. 数字/HP表示、MAP操作、中断保存/Continueを保全。

エミュレータ取得・buildは停止し、今回のCHD実動確認は本人が行う。上記の実動項目は未実施のまま成功扱いしない。全campaignの事前証明を条件にしない。未対応は明記し、成功前に全対応と呼ばない。カイの精神変更はまだ開始しない。

## 復元状態

今回の実行環境では前作業rootが見つからなかった。Gitの自作ソースはcommit `9ca6ca362950af26314da5c5bbece87e85bcd1da` に保存済み。専用作業rootへ必要ソース、対応UI CHD、旧runtime/PSTバックアップを復元し、入力hash・ZIP CRC・全manifest payloadの一致を確認した。旧PSTから既存parserでRAMを復元したが、新native版の実行はまだ行っていない。入力・旧配布物を上書きしない。APK v8は以前の生成・検証記録を保持するが、この環境での現物復元は未完了、Drive未保存。

旧TIM読取解析の拒否された操作は再試行していない。過去の止まり方は[shifted-runtime記録](../native-build/shifted-runtime/REPORT_ja.md)、旧配置根拠は[native-loading記録](../native-loading/REPORT_ja.md)を参照する。旧設計を安全と読み替えない。

## 最初のコード実測（未接続）

元VMのhandler返却0によるyieldと、D0の元true/false分岐を復元RAMで確認した。[resident D0 gate](resident/README.md)は元分岐を一度だけ選ぶ未接続MIPS試作で、code424B＋state32B、focusedモデル68項目が成功した。入力発行・loader・表示・次戦への接続は未実装、完成controllerが928Bに収まるという証拠ではない。

`inspect_media.py` は既存ISO/sector検証器を再利用し、固定UI imageからBOOTとMAP_EFFをfresh private出力へ読むための自作準備script。承認済みchdman 0.276で媒体を展開・verifyし、このscriptでBOOTとMAP_EFFを取得した。元入力hashは保持、BOOTは既存codegen元と一致した。MAP_EFFの実ファイル長だけでは安全な配置は確定しない。原VRAM退避の書込み範囲・loader寿命を確認しながらnative表示controllerと入力gateを実装中。独立エミュレータ取得は中止し、ここでは静的・構造・差分・CHD整合を確認する。旧高RAM配置・拒否されたTIM読取解析は再実行していない。

## 追加の今回要件

プロローグR1早送りは、実BOOTで従来最大2内部更新/callbackを確認した。通常速度・本文・BGM・既存全文skipを保持し、R1時だけ最大6更新（従来早送りの約3倍）にする最小修正を進める。まだ生成媒体への統合・実動確認は完了していない。

第三次の戦闘skip完成後にPS1版EXへ適用するための[再現・移植手順](PORTING_PROCEDURE.md)を保存する。EXの実装には着手せず、SRW3固有のアドレスを流用しない。

## 現行配置：拡張RAM対応エミュレーター向け

通常2 MiBの追加配置案では既存rendererの固定データと衝突し、MAP_EFF末尾も元decoderの辞書参照・sector単位転送がある。これらを安全と読み替えず、現行版は8 MiB RAMを有効にした対応DuckStationへ対象を限定する。元のheap・MAP_EFF・2 MiB内のゲームデータ配置は変更しない。

低2 MiBの起動wrapperが自分のprobe用wordと、その+2/+4/+6 MiB bankをuncached経由で独立性検査し、元wordを全て戻す。失敗時は追加fileを読み込まずskipのhookも公開しない。成功時だけ追加code/stateを拡張RAMへ読み込み、長さ・CRC・全hook変更前命令を確認しcache flushして公開する。これは新実装中の設計で、まだ実動成功ではない。

prologueの6更新変更は媒体BOOTの独立差分とするため、拡張RAM不成立の通常ゲームfallbackでも保持する。旧CHD・APK/PortMasterは別に保持する。エミュレーターはcold bootで起動し、旧2 MiBステートから継続しない。Android版DuckStationでの設定場所は未確認で、desktopの手順をそのままAndroidへ転記しない。

一次資料：[DuckStation RAM実装](https://github.com/stenzek/duckstation/blob/master/src/core/bus.cpp)、[RAM定義](https://github.com/stenzek/duckstation/blob/master/src/core/bus.h)、[公式Console設定UI](https://github.com/stenzek/duckstation/blob/master/src/duckstation-qt/consolesettingswidget.cpp)。ゲーム内RAM windowレジスタの書換えだけで物理RAMが増えるとはしない。
