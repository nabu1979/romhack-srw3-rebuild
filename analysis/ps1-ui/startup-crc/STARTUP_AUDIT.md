# 起動から最初のロゴまでの遅延：限定調査

CHDとAPKの両方で遅いという本人報告を対象とする。実際のロゴ表示時刻／区間計測は未取得。以下は実装から確認できる負荷であり、支配的原因や短縮秒数の証明ではない。

## CHD wrapperの追加負荷

旧wrapperはBOOT header 2,048 B、body 1,230,848 B、低RAM core 32,768 B、CPUコピー先core 32,768 Bをそれぞれbitwise CRC32で確認する。計算式72*N+7では4回合計93,487,132 MIPS命令となる。BOOT bodyをwrapper内で二重に読み込む構造ではない。追加ファイル読込み・seekとCRCはAPKには存在しないため、両方式の共通原因とは断定しない。

今回の最適化はCRC32のpolynomial/init/final、全対象範囲と不一致時の拒否を維持し、16entry表による2nibble更新へ変更するもの。検査の省略・原ゲーム待ち時間の削除は行わない。実装・命令数・同値確認の最終結果はmedia配下の記録に従う。

## 元ゲームの共通起動処理

原BOOT 800688D0はCD/音声/GPU/pad初期化後script0へ進む。1062Fから16C01への初期列にある7A/00は800DDB70でCD状態80150D50==2を待ち、60/05は800DBF04で801565F9==0を待つ。固定秒sleepではないため、ready前へ進める変更はしない。

16C1Dの0A/0001は80069FE4による1tick待ちで、長い固定待機値ではない。GPU初期化8006947Cはmainとscript0の0D02から呼ばれるが、後者はmode変更後なので片方を不要とは証明していない。主loopのVSync同期も維持する。最初のロゴのasset送信PCは未同定。原初期化の削除・グローバルFPS変更を今回の最適化に含めない。

## APK側（調査のみ）

public/android-baselineのLauncherActivityはonCreateのcheck(false)とPlayのcheck(true)でVerifiedImport.validを呼ぶ。同関数は対象CHD全347,569,213 Bを読みSHA-256照合する。RuntimeFiles.prepareも既存companionを照合する。この重複I/Oは実在するが、本人がいう待ち時間のどこまでを占めるかは未計測。署名APK再buildや検証cache変更は今回行わない。

## 保存と確認の境界

本人確認済みCHDとKai単独版を保持し、Kai＋CRC変更は別媒体へ出力する。静的／モデルのCRC同値・破損拒否、媒体差分／CHD整合を確認する。実エミュレーターは取得・起動せず、実起動時間とゲーム動作は本人確認と区別する。原媒体・rawログ・ゲームデータはGitへ保存しない。

## 初回ゲームメーカーロゴまで：追加の有限追跡

対象はSony/PlayStationロゴでも、新規開始後のテロップでもなく、本人指定のゲームメーカーロゴ。元ゲーム共通部分の遅延原因はまだ確定していない。CRC最適化の完成をこの調査の完了とはしない。

原mainは68984/68988で69850(0)を呼ぶ。script table10614→10618のentry0から1062F、03の相対分岐から16C01へ進む。16C34のopcode12はgp+1037（8013C0FD）を読み、値0なら16C4A A2/00/00へ、値1なら別の入力分岐へ進む。BSS初期値は0で、有限初期列に直接setter opcode11/13は無い。0D1D/1Eは別のtask状態wordを操作する。全間接writer/割込みを含む実行時値保証ではない。

この値0の枝ではA2 mode0がE994Cを通り、E998CでZ_SMAP.BIN chunk17を同期読込みする。原BIN先頭sectorを既存readerで検証しindex8 Bだけ解釈した結果、chunkはfile offset581,835から6,111 B、先頭sector内offset203 B、4 sector=8,192 Bのpayload転送となる。末尾余りは1,878 B。画像/圧縮payload自体は未解析。旧TIM reader拒否対象の解析・代替実装は再試行していない。

元展開・画像転送・E9A8C DrawSyncの後、A2/01がE97AC callbackを登録し、A1/02がその終了を待つ。同engineは別場面のテロップでも使われるため、この関数名だけで素材をロゴと断定も除外もできない。81/09は設定書込みであり画像readではない。前段80/00(4)はprimitive初期化、80/05はwindow template、80/07(4E)はcallback登録である。

ここまでで大量の固定sleepや大量の初回候補asset readは見つかっていない。しかしSDK初期化・CD-ready・同期read・展開/転送・初表示の各区間が何秒かは未計測で、どれが支配項かは判定できない。過去coldboot試験のopening_entry VSync5,670はSTART/○を固定frameで送る試験scheduleを含むため、起動→初回ロゴ時間として使わない。

### 次の判断に必要な実証

不足はロゴの素材/初表示との対応と、1回のcoldbootの区間時刻。最小計測点は原main到達、CD/audio初期化完了、最初の該当asset read開始/完了、初回描画である。本人のおおよその待ち秒数は症状の尺度になるが、それだけではCPU/CD/描画待ちの原因分離をできない。既存ログにこれらの時刻はない。必要なら別途計測用変更を提案し、元ready待ちの削除や順序入替を推測で行わない。エミュレーター取得・実行は再開しない。
