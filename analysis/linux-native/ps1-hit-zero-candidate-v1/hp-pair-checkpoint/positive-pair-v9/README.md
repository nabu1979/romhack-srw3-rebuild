# v9 — sourceで限定した正の非致死攻撃・反撃

状態: 限定実装・host全3mode・実ゲーム表示/復元/commitを検証済み。全戦闘完成ではない。保存結果はremote commitの読戻しで判定する。

## 変更

選択slotからunit record、encoded weapon、entry-relative weapon recordを解決する共通部品を追加した。ただし許可規則は有限で、未知のslotや武器を自動採用しない。既知のunit224→211、両slot1、weapon825→783だけを新しい正のpair表示へ許可する。両武器の原recordは同一だが、補正後effective metadata全体の同一性を主張しない。

元計算のflagsが両側3、両damageが正かつ各recipient HP未満であることを必須とする。actor/rawの範囲、present/withdrawn、selected raw一意性、link/substituteなし、source、RAM owner/epoch/receipt/calculationと選択行・結果の保持を検証する。新contextがactiveな間は旧profileへ形を変えても迂回できない。元ゲームの計算・入力結果・commit処理は変更しない。

旧classifier、命中zeroのPair、v8の致死防御・撤退receipt、音・元presentationは変更しない。今回の実入力は通常UIで反撃武器を選んだ保存点であり、HPや結果を書き換えたfixtureではない。

## 未対応の整理

- 正のpair: 本候補の有限source以外のslot/武器は未認証。既存1/2と1/0の経路はそのまま保持し、全て同一classifierへ移したとはしない。
- zero: primary zero＋正反撃の既存限定経路以外、counter zero・両zero・guard zeroは所有権と表示順を別途確認する。
- 防御: 既存23と固定victimの2B以外、22・critical等は未認証。
- 致死: counter lethal、未知pilot/後続は別。数字を表示できることと撤退後続の認証は独立。
- miss/evade: zero hitと同一視しない。未認証表示部品の長時間探索は行わない。
- 反撃なし: flags0だけで不存在を推定しない。既知sentinel以外は別契約。
- 特殊効果・substitute・link: recipientと資源契約が異なるため拒否を維持。
- 外部mission全体の入口/CFG認証、全RAM/RNG不変、全campaign、実機、可聴音は本変更では証明しない。

## 再現

`run_tests.sh`は既存private入力の読み取りと合成host検査を行う。元入力・PST・raw RAM・ゲーム由来生成C・実行binaryはrepoに含めない。buildはv8の統一header/objectを保持し、bridgeのみを隔離再構築する。本人向け試用packageは完成まで更新しない。

## 検証結果と差の保持

[host](HOST_TEST_SUMMARY.json): context133784、Binding23836、Machine75174チェックをO2/UBSan/ASan+UBSanで各成功。[build](BUILD_SUMMARY.json): v8からbridge 1TUのみ再構築、旧596対象hash不変。[runtime](RUNTIME_SUMMARY.json): 両側数字とHPゲージ、pool2560byte/metadata復元、元commit1、MAP左右操作を確認。画像は別の表示再生で目視した実composed frameで、連続全frameではない。

最初の通常○は同保存入力でも元計算がcriticalへ変わり比較不成立。後の同元outcome対照ではHP/EN/ammo/pilot/資源/金/EXP等の意味fieldと原flags/damageが一致したが、これは後選択の条件付き比較であり、一般的な○/□同等性やRNG不変を証明しない。raw actors=falseは選択actorの点滅bitだけの差として保持（原writer/consumerに整合、動的最終writer traceなし）。result_records=falseは表示scratch差。途中snapshotをMAP完成と誤認せず、最終比較にはVM80010D03/depth0と通常方向操作後の保存点を用いた。quitのbusy返答と実process exit0を別に記録した。

次は個別unit/weaponの追加ではなく、[カテゴリ別の完了計画](../COMPLETION_PLAN.md)に従い原計算receiptと表示能力の共通契約を実装する。
