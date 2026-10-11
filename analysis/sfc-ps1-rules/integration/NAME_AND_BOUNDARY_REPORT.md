# 同一対象の照合と、移植時に保持する境界

## 1. ガンダムをIDではなくconsumerで対応付けた

SFC機体ID39（0x27）とPS1単品機体ID1は、各版の名前参照命令・辞書・原font字形からガンダムと確認した。さらに機体の武器listが指す能力IDと武器名の表示経路を辿った。

| 項目 | SFC ガンダム ID39 | PS1 ガンダム ID1 |
|---|---:|---:|
| HP base | 1500 | 1500 |
| EN base | 100 | 100 |
| 装甲 base（戦闘scale） | 120 | 120 |
| 限界 base | 145 | 185 |
| 移動 base | 6 | 6 |
| 運動性 | 同じ役割の独立fieldなし | 32 |
| ビームサーベル | 武器ID52、base power400 | 武器ID1、base power400 |
| ビームライフル | 武器ID56、base power550 | 武器ID2、base power550 |
| バルカン | 武器ID362、base power300 | 武器ID3、base power300 |

この小範囲では、ガンダムと武器3名の終端込みcode列も両版で一致した。全codecの互換性を保証するものではない。

名前・武器への接続は、同じ数字のIDを同一対象とする推測ではない。武器の威力一致も、射程・弾数・EN・適応・最終damageの全仕様一致を意味しない。

このガンダムに同じ5段の改造を算術上適用すると、HPはSFC3000/PS12500、ENは150/130、限界は195/215、装甲は両方370となる。入力は上限内であり、既に確認した増分表から算出した値。実menuを5回操作した試験ではない。

基礎HPや武器威力が同じでも、限界・能力の成長・改造・戦闘式・当否制御が異なる。元の数値の一致部分を活かしつつ、正本であるSFCのconsumer単位で移植対象を選ぶための具体例になった。

## 2. アムロは同名slotを一つに決めない

SFC pilot3は短名アムロ、full nameは「アムロ レイ」。PS1 pilot151/181は双方「アムロ＝レイ」で、確認したbase・growth-modeが同じ。PS1には同名でもbase全0のpilot10もある。

- 同名候補と、実シナリオで使用するrecord/年代/portrait variantを分ける。
- SFC pilot3 → PS1 pilot151または181を、まだ一対一の確定変換として保存しない。
- 機体record先頭のresourceらしいfieldをname IDと誤認しない。PS1 UIが参照するのはeffective/workのstat ID。武器recordの別fieldもname IDではない。
- 全角イコール、空白、全半角等の表記差をUnicode転写した。元ROMにUnicode名が入っているわけではない。

詳細: [SFC name mapping](../sfc/name-mapping/REPORT_ja.md)、[PS1 name mapping](../ps1/name-mapping/REPORT.md)。公開は少量の名前・数値・hash・自作decoderのみで、font/previewを含めない。

## 3. SFC反撃判断は「分かりやすい式」へ直さない

[原routineとbsnes34境界入力](../sfc/counter-ai/REPORT_ja.md)で、防御条件は次の両方と確認した。

1. `ceil(core予測damage / 2) < 現HP`
2. `装甲raw × 5 > raw直感`

同値は回避。直接比較するのは反応ではなくraw直感で、集中相当flagによる直感+50もこの比較に入れない。一方、反応は上流core damage経由でHP条件に間接影響し得るし、集中は命中/回避率に別途影響する。

damage201/HP101では切上げ見込み101により回避を選ぶ。実際の防御damageは切捨て100なので、数値だけならHP1が残る場合でも選択は変わらない。再構成で両方をfloorへ統一するとSFCの挙動を変える。

[後続の戦闘境界比較](COMBAT_BOUNDARY_REPORT.md)で、PS1の二択核とpolicy主分岐まで接続した。武器選択AI全体や特殊gateは未完了で、両版のAI差分全量を説明したものではない。

## 4. PS1の5/10段flagは、書込み経路と解禁時点を分けた

[flag68解析](../ps1/flag68/REPORT.md)で、D0/00/u16のscript命令がstate+A8 bit08を立てることを、原VM＋setter/getterの自作6ケースで確認した。実scenario block64のentry2から52bytes先にある命令境界も確認できた。

続く[entry選択元の追跡](../ps1/flag68-entry/REPORT.md)で、file ID14が3_SCE.BIN、state+0x12のselector64がblock64を選ぶ接続を確認した。通常の別buffer配置で、selector64・block64読込済みの状態から共通subroutine80016FEBへ入ると、E8 FF02でentry2を選びE8 FFFAでVMへ渡す。別候補のselector74条件は64では通らない。

原E8 handlerを実block64の私有copyに対して6case実行し、entry2 pointer選択・returnstack・PC・flagsが一致した。1caseでE8を2回、内部resolverを1回呼ぶ。archiveの先頭命令を実行する前で停止しており、既存D0/68の原VM6caseとは別の限定実行である。

ただしarchive block64を「第64話」と呼ばない。selector64が設定される物語上の条件、共通subroutineの全startup到達条件、scenario名、graphics/audio待機解除、後段のflag変更は残る。現時点では「何話で10段が解禁」とは断定しない。menuが同じbitで5/10を選ぶことは静的consumerで確認済み。

## 次の比較単位

- 同名アムロslotの使用シナリオ/portraitを追って、変換先候補を絞る。
- 対応するガンダムの残りの武器field、pilot能力名、各modifierの順序を比較する。
- 判明した行動選択接続点に必要なSFC入力adapter、武器選択AIの残り、限定selector条件の意味を整理する。
- 既存UIや改造本体の実装を先行させず、確定したconsumerと不明な到達条件から移植工数を分ける。
