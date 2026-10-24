# Android v8: 移動後の攻撃で□を受け付けない不具合

## 原因と修正

通常UIで移動→攻撃→命中率確認へ進み、旧版で□が受け付けられないことを再現した。確認画面・命令・depthは移動前攻撃と同じだが、元scriptへの戻り先が異なる。旧認証は移動前の1種類だけを許していた。

元scriptと実到達を確認した2種類の戻り先だけを、入力認証・戦闘receipt・診断表示で共通認証する。depth1、確認画面、入力release/edge、source page、同tokenの全prefix、元commit/終了の確認は維持する。途中で別callerへ差し替わった状態も拒否し、無条件unlockはしない。

## 必要最小限の確認

- focused試験：両caller、通常/移動後の連続4組、途中menu□→正規prompt/release、元commit/outer終了、誤caller/depthと発行後のcaller変更拒否。旧版の同試験は失敗、新版は成功。
- 実比較：同じ移動後promptから旧版□は非受理、新版□は数字2側→pool/metadata復元→元commit/outer完了→MAP→通常左右操作→正常終了。
- 通常○対照と元flags/damage、12機分のactor/raw・資源・金・経験値・VM等が一致。表示scratch差は生値falseとして保持し、全RAM/RNG一致とはしない。

この症状のローカル原因・修復は確認したが、端末での修正版確認は未実施。移動後だけが全問題の唯一条件と断定しない。v7背景修復・nearest整数表示・既存音声処理・診断を保持し、音声遅延が改善したとはしない。カイ変更は未着手。

詳細：[v31 source/試験](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-moved-attack-v31/README.md)。

署名APKを生成し、構成・ZIP CRC・同鍵署名・27 assets/Java DEXのv7同一を確認。65,567,721 bytes、SHA256 `071e7be4c1b2001ab790ff0bef09f55b02239635392f2847033ff9d646822b6d`、versionCode8。Drive保存は新承認待ちで未実行。
