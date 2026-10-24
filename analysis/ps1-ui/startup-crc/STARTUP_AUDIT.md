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
