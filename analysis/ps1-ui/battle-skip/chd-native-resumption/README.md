# CHD単体skip — DuckStation 8 MiB版

## 現在地
元UI統合CHDから、独立起動wrapperと32 KiBのMIPS skip制御を持つ別CHDを生成しました。最終版は `SRW3_UI_20261024_CHD8M_skip_prologue6x_v2.chd`（347,573,626 bytes、SHA-256 `498e0a2e112c09813dcdbdab2f1d4d55516ece84f68886d5cca5d0154eafec8e`）。39sectorの変更限定、逆復元で原BIN一致、CHD verify、再展開BIN/CUE全byte一致、原入力不変を確認済みです。本人承認後、既存非公開Driveへ4分割ZIPとして保存し、全4本の全byte再取得・結合ZIP CRC・展開CHDのhash一致を確認しました。配布記録は[DELIVERY_SUMMARY.json](media/DELIVERY_SUMMARY.json)。Android／PortMaster成果は保持します。本人から**想定どおりの動作・移動後skip・画像乱れ解消**の成功報告を受けました。[本人確認記録](USER_VERIFICATION.json)。こちらではエミュレーターを実行しておらず、全campaign／全分類／音の個別確認へは拡張しません。モデル成功やCHD verifyを戦闘動作成功とは表記しません。

## ダウンロード後
`SRW3_CHD8M_skip_prologue6x_v2.zip.001`〜`.004`の4本を同じフォルダへ保存し、分割ZIPの結合に対応する解凍機能で`.001`から展開する。特定Androidアプリの対応は未確認。拡張子をCHDへ変えるだけでは使えない。通常ZIPのみ扱える場合は001→004順でバイナリ結合してから展開する。元の単一CHD保存はconnectorの100 MiB上限で書込み前に失敗し、分割形式へ本人承認のうえ変更した。

## 使う環境
- 対応DuckStationの **Enable8MBRAM** を有効にし、新CHDをcold bootする。設定場所は版により異なり、Android版UIの場所は未確認。
- CHDだけでは8 MiB設定を有効にしない。旧2 MiB savestateから再開しない（stateがRAM量を復元する場合がある）。
- 標準2 MiB／独立bank検査不成立では追加skip用フックを公開せず、通常ゲームを起動する。
- 元CHD・旧版・セーブを保持する。APK v8は今回の配布対象ではない。

## 実装
□の新しい押下を正規戦闘確認画面で受け、通常攻撃／移動後攻撃／敵側反応を元入力処理へ渡す。元89/04計算→既存無演出分岐→元共有後処理・撤退会話→追加数字/HP表示→元89/05結果確定を利用し、計算・報酬・資源更新を二重実行しない。元89/09全体やhost B9監査機械の移植は行わない。

起動wrapperは自分の所有wordと+2/+4/+6 MiB bankをuncachedで検査し、全元値を復元する。成功時だけcoreを低RAM stagingへ読み込み、長さ・CRC検査→CPUコピー→コピー先CRC→cache flush→全変更前命令照合→フック公開を行う。BIOSの拡張RAM直接転送を前提にしない。元heap・MAP_EFFと元ゲームの2 MiB配置は不変更。

表示は元数字/ゲージ/命中0部品を再利用し、task pool全2560 B・metadataを退役後に復元する。次のwindow背景生成で静的template部分を再構築し、古いpacket形式を残さない。プロローグR1は最大2→6内部更新（従来早送りの約3倍）。通常速度・本文・BGM・全文skipは保持する。

## 対応範囲と限界
- no-link通常pair、FB/FC/FD単側の通常命中・miss・命中0・防御・致死を分類する設計。
- linked／身代わり、回復、modifier40、mitigation80/100/180、未知分類は元routeへ戻す。**APK v25全機能との同等性、全戦闘対応ではない。**
- 表示開始前の安全な拒否は元commitへ戻るが、表示成功には数えない。表示中の所有権異常は無条件解除／他ownerへの復元をしない。
- モデルの原関数はABI stub。本人から想定どおりの動作と移動後skip・画像乱れ解消の確認あり。各分類・連続/通常戦闘対照・保存/Continue・速度/音の個別確認までは主張しない。

## 再現・証拠
[resident実装とmodel](resident/README.md) ／ [表示](display/README.md) ／ [媒体recipe・最終集約](media/README.md) ／ [再現・EX移植手順](PORTING_PROCEDURE.md)。
承認済みchdman 0.276で別媒体を生成し、差分・逆復元・verify・再抽出byte一致を確認する。ゲーム由来入力／payload／媒体はprivate保持し、Gitには自作recipeと集約だけを保存する。

旧高RAM案、固定rendererデータと衝突するheap carve、MAP_EFF末尾のsector/辞書競合を持つ2 MiB案は採用しない。拒否された旧TIM reader解析を再試行していない。元source復元はcommit9ca6ca362950af26314da5c5bbece87e85bcd1daを基準に、旧入力と成果を保持した。

この成功版を固定保持し、[カイLv1「根性」→「偵察」](../../kai-spirit/README.md)の最小変更を別版へ実装・媒体整合確認しました。単独uploadはせず、起動CRCの同値高速化と合わせた[更新版](../../startup-crc/media/README.md)を生成・非公開Driveへ4分割保存し、全byte読戻しを確認しました。新追加部分の実動確認は未実施です。EXはSRW3の良好な実動結果を本人が確認してから開始する。build完了だけでは着手しない。
