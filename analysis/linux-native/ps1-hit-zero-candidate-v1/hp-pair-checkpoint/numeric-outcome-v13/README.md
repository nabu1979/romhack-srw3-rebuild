# v13 — missを命中0と区別する共通表示mask

v12の元計算receiptに、元side0/1・recipient・result位置を保持した表示maskを追加。missを0ダメージhitに変換しない。片側missでは命中側の数字/HPだけ、両miss/単側missではmetadata・Display・SE・pool leaseを開始せず、同receiptを再照合して元commitへ進む。新しいMISS文字やimpactは捏造しない。

## 元処理との対応

89/09側97614..97620はprimary flagsのhit bit2が無ければ979B0へ分岐しhit-effect enqueueを飛ばす。979B0以降・元commitを省略する意味ではない。miss集合は通常pair/FBが0/1、FC20/21、FD30/31、damage0のみ。critical付きmiss・未知bitsは拒否。命中positiveはv12集合、命中0と致死は別契約を維持。

`Display::start` のmaskは元Side配列を並べ替えず、選択された元side番号から処理する。非表示側damageは0必須。default呼出しは従来全side。source/結果/actor/raw不変とpool完全復元を保持する。mask0はDisplayに渡さない。

## 最小確認と限界

- 17 focused outcomeチェック、4 renderer scenario、bridge entry順序。side1のrecipient/数字・pool復元、primary-only、mask0 no-write拒否、旧default両側を確認。
- 実FD miss-onlyが元長アニメfallbackを使わず元commit1→MAP方向操作・exit0。数字/hit-zero/SE/overlay leaseなし。
- 直前v12の同元miss outcome・元fallback対照と、11actorのraw/HP/EN/ammo、資源、金EXP、participants/actions、元result、VMの全9集約項目一致。これは別binaryの元route対照で、同binary○/□や一般RNG不変の保証ではない。
- mixed hit/missの元side1保持はhostで確認、全組合せを実ゲームで再試行していない。renderer試験にactive calculated fixtureを誤用した初回rejectは保持し、既存renderer-ready fixtureで確認した。production guardを緩めていない。

[集約検証](RUNTIME_SUMMARY.json) / [build](BUILD_SUMMARY.json) / [前版](../numeric-single-v12/README.md) / [残カテゴリ](../COMPLETION_PLAN.md)

復元はv12内部buildを基準にbridgeとpresentationの2TUを同v13headerで再構築する。Binding/Machine/source/slotは不変更。原媒体/private生成物はrepo外。本人用packageは作らない。音の可聴性・実機は未確認。
