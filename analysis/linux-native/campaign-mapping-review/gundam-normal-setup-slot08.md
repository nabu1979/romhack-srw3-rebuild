# Gundam normal setup: existing slot08 read-only review

2026-10-18。親が通常操作でslot05を読み、phase終了とシャア登場会話を進めて作成した通常保存を、既存PST形式として読み取った。workerによるゲーム実行、入力送信、observer/logger、保存/guest値の変更は0。

## 今回の確定事項

新しい正常保存は `private/gundam-normal-setup001/saves/openbios/state_8013C000_slot08.pst`。

- 1,477,887 bytes
- SHA-256 `017c6cc1009c54b295816c8c57beb19868fa6210200050d603eba306f212f72a`
- 既知v9 header、19sections、RAM2MiB、CPU524bytes。全section framing、重複tag、flags、zlib終端/長さ/最大サイズを検査。
- 読取り終了時のfile hash一致。既存slot05/07も再読取hash一致。
- scenario selector1、map selector1、environment mode9。番号空間は前稿と同じく区別する。
- 保存VM operand80010D03 / depth0。これだけからplayer turn番号や選択actorを推測しない。

|対象|map / row / robot / pilot|座標|HP / EN|L / 気力|今回の資源・状態|
|---|---|---|---|---|---|
|Gundam / Amuro|10 / 0 / 1 / 181|(6,20)|1500 / 100|8 / 100|rifle map0弾10、vulcan map1弾5、機体stage全0|
|既知Dra-C|62 / 22 / 224 / 322|(3,15)|800 / 95|4 / 100|map0弾5、機体stage全0|
|既知GM / Hayato|7 / 9 / 211 / 170|(3,20)|900 / 80|今回この追加読取ではL/気力を出力していない|他2保存でも同じ座標/HP/EN|

GundamとDra-Cはいずれもtile24、movement environment1。両者の距離は `abs(6-3)+abs(20-15)=8`。旧slot05の16から接近しているが、rifle上限4の外。

GM7はslot05・新slot08・旧slot07の全てで(3,20)。旧run007の「moved」という画像ファイル名から、この個体が別座標から移動したと推定しない。今回の3保存の値を根拠にする。

## turn/phaseの証拠を分ける

新slot08のRAM内turn数fieldそのものは、今回のsource範囲ではconsumer同定していない。raw byteをturn2と命名しない。

一方、親がその後に通常UIで開いた既存 `phase_menu2.png` をread-onlyで目視し、**turn2**表示を確認した。SHA-256は `9aaf86024215422e1eb310dee57f11f1f62da4ec9f0c7960de0f9718c2bba8e2`。`phase_confirm2.png` のhashは `a4ae4337ad32b671ff32e91cbfd451ab8ea47dc9efe19ece849334781aee206e`、turn2/未終了9体という親の通常操作報告がある。

したがって「slot08作成後の操作可能mapから、通常UIでturn2の自軍phase終了を選べた」は支持される。保存byteと後続画像の完全同時性や、frame/clock値は主張しない。

## 次の通常到達経路

前稿の候補は維持し、距離を8へ更新する。

1. Gundamを(6,20)に残す。今rifleは射程外。
2. 原UIでphaseを終了し、敵が接近する通常進行を使う。新しい移動命令やactor再配置は不要。
3. 既知Dra-CがGMへ攻撃した場合、原UIの防御/回避等で敵の生存を保てるかを親が通常操作で検証する。戦闘の結果と他敵の動作は既存保存値から決めない。
4. 次の操作可能player mapで通常保存し、Gundam10/row0、Dra-C62/row22の実座標・生存・HP/EN/気力・弾・状態をその新保存から再確認する。
5. そこで距離1..4だから自動admitするのではなく、無移動rifleの通常UI資格、exact敵応答、SFC対象条件、単発resource commit、player-first kill/cleanupを独立profileへ結ぶ。

親の最新報告では、turn2の通常phase end後に既知のGM/Dra-C反撃promptへ進み、防御を通常選択中。次player mapのslot09保存は予定段階であり、本稿はslot09が作られた/正しいとは扱わない。

今Gundamを4歩近づける案は、移動した同じ行動のrifleを許可できないSFC gateに触れる。Gundamを不動にする経路を優先すれば、この新profileへ一般移動判定を同時追加せずに済む。ただし後続turnでの行動可能性は新しい正常状態と原UIの判定が必要。

## profileの未閉鎖条件

`gundam-player-first-candidate.md` の契約は保全する。距離4の到達だけでは完成しない。

- 非武器enemy responseの意味とSFC policy fallback、防御/回避の数値補正
- 有限rifle ammoの成立射撃一回消費、miss/cancel/先手撃墜の境界
- プレイヤー先手result direction、抑止counterのdraw順、敵除去・reward/経験値/cleanup
- live status/parts/level/stage/HP/EN/気力・選択actionのadmission時再検証
- host RNG/ownerの保存・restore寿命

新しい通常saveは到達調査の根拠であり、未来callsiteへその可変値を流し込むfixtureではない。原データbytes、生成C、画像本体、全tableを本稿へ保存していない。新license grantとGitHub書込みは0。
