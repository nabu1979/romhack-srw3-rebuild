# Gundam normal setup: slot09 and saved cursor position

2026-10-18。親が通常の防御2戦後に操作mapへ復帰し、作成した正常保存をread-onlyで調査した。workerからのゲーム実行・入力・観測command・guest変更はない。

## 距離4への通常到達

対象: `private/gundam-normal-setup001/saves/openbios/state_8013C000_slot09.pst`

- 1,482,355 bytes、SHA-256 `a893b2c5342236360683c84bff5461e8d89ed63636315fcc4345833949f420ec`
- 既知PST v9 / 19sections / RAM2MiB / CPU524bytes。framing、zlib終端/長さ/上限、入力hash不変を確認。
- scenario1、map1、environment mode9、保存VM operand80010D03 / depth0。

|対象|map/row/robot/pilot|座標|HP/EN|L/気力|ammo map0/map1|
|---|---|---|---|---|---|
|Gundam/Amuro|10/0/1/181|(6,20)|1500/100|8/100|10/5|
|既知Dra-C|62/22/224/322|(3,19)|800/96|4/100|5/0|
|GM/Hayato|7/9/211/170|(3,20)|565/80|2/102|5/8|

全3個体で機体stage4項目は0、tile24、movement environment1。Gundam→Dra-Cの距離は4。Gundamを移動させず、対象Dra-Cを生存させた状態へ通常操作で到達したという親の報告と保存内容が整合する。

旧slot07のDra-C EN91を使わない。新保存では96。ここからさらに操作・戦闘があれば、全可変値をadmissionで再取得する。Gundamのscene/actor/rifle source対応、SFC space係数、range4のsource根拠は前稿から再利用できるが、選択actionの完成や発射済みを意味しない。

親の `phase_after_defense.png` は操作map、`player_phase3_menu.png` は「移動・攻撃・精神・能力」のunit menu。後者はturn数そのものを表示していないので、ファイル名からraw turn3 fieldを認定しない。

## cursor tileは元consumerで確定できる

既得terrain consumer8009AAC0..8009AAF4は、base801503D8を使い次でtileを参照する。

- X = u8[801503EC] + s8[801503DE]
- Y = u8[801503ED] + s8[801503DF]
- tile = `[80150CF0] + 64*Y + X`

この52-byte範囲のSHA-256は `98dce1b18ffb0eb880ffea23f9a8742636f2f3b893715479a53a9875460b9b92`。既存primary資料のpin、承認済UI BOOT、slot09の保存codeが一致した。

slot09の四値は9、-7、6、18なのでcursor tileは **(2,24)**。その座標にある唯一のoccupied actorはmap0 / row1 / robot52 / pilot152で、既知White Base/Brightの対応と一致する。Gundam(6,20)との座標差は(+4,-4)。

これはcursor上のunit同定であり、通常unitmenuの全owner producerを証明したものではない。8013C13Cのbyte0は既知weapon-menu consumerではactorを選ぶが、全map状態で常に最新cursor actorだとは今回証明していない。座標同定とmenu所有を分ける。

その後、親は部隊表の先頭Gundam/Amuroから通常jumpし、attack→weapon listへ到達したと報告。よってcursor推定に依存せず、通常UIによる明示的なactor選択へ進める。rifleの表示4行目と実mount slot1は別。8008CB系のlist並べ替えがあるので、UI行番号をraw selected slotへコピーしない。

## 次の境界

対象選択後・発射前の確認menuで正常保存ができれば、その保存の選択actor/weapon/actionを既存source consumerに照合できる。ただし確認menuの保存は戦闘callsiteそのものではない。敵非武器response、防御/回避補正、finite ammo commit、先手致死/cleanup、RNG/save寿命は独立player-first profileの未閉鎖条件として維持する。

本稿には原コード、RAM/ROM/保存payload、画像本体、全tableを含めない。他source変更、GitHub書込み、新license grantは0。
