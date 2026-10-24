# Android v3：再受付・画質・診断

本人報告：v2で戦闘省略は動作したが途中から□で開始できない。通常戦闘を挟んだ可能性は本人の仮説であり確定条件ではない。また頻繁なフレーム低下とぼやけが報告された。

## 対応

- 正規outer exitが完了した後、次promptまでの一時的source観測拒否で過去の完了receiptだけを失い、lockが残る静的経路を修正。現在の失敗frameは認可せず、次の完全認証済みpromptで新たなrelease→□を必須とする。未完了/commitだけ/sequence異常/root変更では従来どおり拒否。詳細は [限定再受付source](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-rearm-fix-v26/README.md)。端末症状をこの原因へ断定しない。
- Androidの既定linear補間と640×480論理canvas経由の非整数拡大を除去。nearest＋元テクセルに共通整数倍率で中央配置する。黒余白あり、切取り・縦横別倍率なし。画面が元画像より小さい例外はnearest fit。元の非正方pixel比補正stretchはせず、ドット形状を保持。
- 1秒周期guest-vblank速度と□受付phase/lock/armed/source拒否理由を既存private起動logに追加。追加FPS画面overlayは出さない。実display FPSや端末原因の確定とは分ける。

## 確認と限界

focused Adapter試験は旧版で失敗、修正版で379確認成功。全ボタン解放を観測後の新しい□単押し、一回性、未完token拒否、旧epoch/root/receipt拒否を維持。配置400ケースで整数共通倍率・画面内収容を確認。Android build/ELF/署名/梱包は別集計。

旧v25 x86同processの通常○→次戦□は元計算・2側数字・復元・commit・MAP操作まで成功し、報告症状はこの既知経路では未再現。最初のrun261は操作時刻不一致で通常戦闘を始めたため対象成功に含めず保持。run262の非zero source/sequence拒否も隠さない。□→○→□の3戦は既知短経路がなく未実施。Android端末での解消は未確認。

フレーム低下の原因は未確定。既存vsyncと別pacerはXORであり、無根拠な速度上限変更をしない。source認証の局所x86計測は通常small群1708B約27µs、strong固定824232B約11.3msだがAndroid処理時間へ換算しない。guardの削除/無効化はしていない。端末logの実測で切り分ける。

ゲーム計算・CHD・セーブ・戦闘分類・SFC仕様を変更しない。旧APK/PortMasterは保持。今回の不具合対応以外の次機能へ進まない。
