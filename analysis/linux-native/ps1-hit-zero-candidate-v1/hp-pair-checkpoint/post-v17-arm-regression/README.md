# v17 ARM64 — 固定版の代表・連続・保存確認

2026-10-24。全471TUをAArch64へfresh buildした同一v17 binaryで、明示QEMUによる必要最小限の動作確認を実施した。実機検証・全戦闘対応・案件全体完成とは区別する。

## 確認したこと

- 1回の初期PST load後、reloadなしの2戦を通常UIで□省略。撤退台詞→12とHP0→原commit、次の防御戦→135とHPゲージ→原commit。両画面を実composed画像で確認。
- 2confirmed/calculation/branch/commit、completed1、timeline1、sequence reject0、token failureなし。pool2560byte/metadata復元は各2回。source reject/cancelledの非zero値は集約に保持する。
- 敵phase末尾の非同期処理を待ち、player MAP→方向/通常phaseメニュー（turn3、資金1000）→新規私的カードにゲーム内中断保存。『セーブ終了しました。ゲームを続けますか？』を視認し、MAP復帰後に正常終了。
- 終了済みカードのコピーで別processをcold起動。通常タイトルのコンティニューを選び、PST loadなしでMAP復帰→方向/メニュー/取消。元カード・binary不変、両runtime exit0。quit応答のbusy/falseは実exit0と分けて記録。
- 保存前とcold後の11actor意味的状態/raw robot・pilot、行動資源/金/EXPは一致。撤退HP0機1件のammoが原serializerの省略/zero初期化と整合して変化し、raw equality=falseを保持。未知差0。

## 限界と除外

初回はdebug listener ready前のload接続が拒否された。後のread-only statusはgeneration0/pending0/last_slot-1で未loadを示し、正常終了後にfresh試験へ切り替えた。これをgame成功には数えない。途中phase/menuの早期snapshotは最終MAP比較から除外し保持。QEMUでは演出/通常起動に時間を要したが、実機速度の推定根拠にはしない。

全RAM/RNG/campaign/物理機/可聴音の同等性は未証明。特殊/link/未認証recipientと未対応continuationは範囲外で、元routeへのfallbackをskip完成へ数えない。原saveの差は源と整合する分類であり新しい動的writer観測ではない。

[buildとABI/依存の記録](../../../checkpoints/arm64-v17-20261024/preparation/README.md) ／ [x86連続・保存確認](../post-v17-regression/README.md) ／ [v17 source](../primary-lethal-impact-v17/README.md)

`launch_internal.py` は私的復元時 `private/arm17-runtime/launch.py`、`collect_runtime.py` は `private/collect_arm17_regression.py` へ戻して使用する自作レシピ。raw入力・card・PST・詳細入力hash・binaryはこのrepoへ保存しない。集約のUI確認欄は実画像を読んだ結果でありcollectorが自動推測したものではない。
