# 分散guard＋SFC係数LUT: 有限案の打切り記録

2026-10-13。前の2336B案を不変に保ち、同じ通常damage関数[8007B598,8007BC0C)だけで、既存入力読取点の再利用とactor×level係数LUTを組み合わせた1案を測った。

## 結論

**host比較は成立したが、code2296B＋data32B＝2328B。1652B枠を676B超過。** 前案から減ったのは8Bだけ。**同じ圧縮をここで打ち切り、追加候補を実装しない。**

- 原版EXE/ROM/RAM不変
- native/game実行0、EXE/媒体/patch生成0、外部write0
- 新frame/new store/永続state追加0
- 別carrier、未知RAM、TIM/parser/helper配置/native skip解析へ接続していない
- in-memory候補SHA256:9b825ad8077a054435f4ba64aa03986c0c14eca9e0e8402c8e7cb4e9aaea5e78

これは有限の一実装案の不成立であり、全設計に対する不可能性証明ではない。oversizeのPCはhost layout counterであり、後続helper領域への配置先ではない。

## 範囲と今回の保証差

対象は前案と同じ既知GM/ハヤトと敵ドラッツェ/DC兵士の2組、2武器、L1〜4、宇宙、機体改造/variant/parts0。PS1 robot211/pilot170/weapon784とrobot224/pilot322/weapon825のみ。SFC pilot161/169は同一recordのalias集合を保ち、一方をcampaign identityとして選ばない。武器改造はSFC能力計算に使わずbase420/350を使用する。campaign初期level政策、予測、当否/RNG、特殊の完全移植は未実施。

今回、unit条件はrobot helper前、robot/pilot ID・level・改造partsはpilot helper前へ移した。元版のbuilder後guardと検査時点が異なる。**早く検査したraw fieldと、その参照に使ったbase pointerがbuilder中に変わらないことは有限host前提であり、callee-saveからメモリ不変を導出しない。製品向けの任意状態fallback保証は未達。**

将来この構造をnative診断するなら、builder後で対象raw値を実測再照合し、不一致をSFC算術の採用前に停止・破棄するobserverが必要。これはnative guardがすべての後発変化をfallbackさせる実装ではない。今回そのobserverを新nativeへ配線・実行していない。

気力はbuilder後のlive raw値とprepared moraleを読み直して一致を確認し、0〜200に限定する。早期保存した気力を使わない。HP/EN/ammo/result writerは元処理が唯一の所有者で、追加減算や結果注入はない。

## s6保持の根拠

pinned原EXEの既知通常damage関数だけをdecodeし、独立reviewでもs6の参照が次の4つだけと確認した。

1. 8007B5C8:元s6をsp+3F8へ保存
2. 8007B714:movement下位2bitをs6へ設定
3. 8007B93C:s6をterrain helperのa2引数へ渡す
4. 8007BBE4:元s6を復帰

save後でのみs6を初期化。bits0〜1はnative movement、mask4（bit index2）はsticky failure、bits3〜5はGM level行index、bits6〜8は敵level行index。元B714は既知v0を2bitへmaskしてs6にORし、B93Cではa2=s6&3だけを渡す。元restoreは変更しない。B718がv0を再loadするので、その直前にmovementをv0へmaskして使う局所変更はlive値を壊さない。

未知caller/方向、途中不適合はfailureを残し、追加の依存readを飛ばして**元builder/helperへ再合流する**。途中から元coreへ直接飛ばない。元helper順・宣言引数・全storeをすべて完走し、その後の算術入口でSFCか元PS1 fallbackかを選ぶ。helperを跨ぐcaller-saved registerへ合否を置かない。

s6保持は既存callee-saved ABIとdeclared helper argumentsの契約による。helper本体を新たに解析した証明ではない。内部s6上位の差を隠して全GPR同一とは呼ばず、whole-hostではnative低位2bit、helper引数、callee復帰を明示比較する。

## 分散した読取と実寸

- 最初の既存UNIT_WORK base loadを再利用し、両既知unit rowの条件を確認
- 既存attacker pilot-scheduling block内のROBOT_WORK base loadを再利用し、両robot/pilot条件を確認
- PILOT_WORK baseは元通常damage本体に直接loadがないため追加readが必要
- modeは既存terrain計算のread位置で検査し、post-builderの独立mode readを削除
- s1 tile、s7 factor、s3 weapon record、sp+379/+3A9 moraleは既存値を利用

byte内訳:
- 既存compacted builder/fallback/tail:1408B
- 初期caller/方向/result/unit guard:276B
- builder内robot/pilot/level guard:308B
- 既存mode読取点へ追加したguard:16B
- s6 movement合流の純増:4B
- builder後guard/lookup:216B
- SFC core:68B
- source生成係数data:32B
- 合計2328B、超過676B

前案の係数LUT化だけなら80B削減の見積だった。今回の実装では段階別rejectの継続・合流、s6へのlevel pack/unpack、現在気力の再読等で72Bが増え、最終純減8Bとなった。重複loadを減らすことと、関数全体が縮むことは同じではない。

## source由来係数LUT

ROMから基礎/成長L項/255cap、defenseの独立limit cap、space適応を導出する処理は前案と同じ。各actor×level行はuint16攻撃分子とuint16防御分子の4B。

- 攻撃分子=(10×attack＋weapon_base×weapon_percent//100)×joint
- 防御分子=defense×joint
- runtime core=max(0,攻撃分子×live気力A−防御分子×live気力D)//10000

GM L1〜4:(50400,16650)、(52200,16830)、(54000,17010)、(55800,17190)
敵 L1〜4:(44650,15865)、(46550,16055)、(48450,16245)、(49400,16435)

rowはlive ID/levelの有限検査から選ぶ。325/357の最終damageや固定方向ごとの結果ではない。sourceの両weapon_percent100を確認してからspecializeする。積差の前に/100等の丸めを入れない。全分子uint16、気力200までの積はu32内。

## host検証と負対照

通常Pythonと-Oで各19 tests合格。詳細validation.jsonとvalidation-optimized.jsonはbyte完全一致。

whole-host797ケース:
- 通常ケース796:SFC229（全level×気力7組224＋資源/合法武器改造stage非所有5）、fallback567
- fallback内に既知5caller×100の500 scalar cases
- helper順・宣言引数・全元store、callee保存/stack/returnは両列で一致
- 追加・既存全codeのload/branch/HI-LO delay、元fallback312B byte同一を検査
- 元saved L4敵/L2GM・気力100でSFC core325/357、元PS1は336/326

残る1ケースは意図的なtemporal負対照。自作opaque helperがcallee-saveを維持したまま、早期guard後にGM raw levelを2→5へ変える。candidateは保存済みL2 indexでSFC core325まで進む。**これはnative fallback成功ではなくraw不変前提の不成立。builder後再照合なら拒否・停止対象。** 一般mutator探索へ広げていない。

whole-hostの命令mapはoversize codeと既存helper PCのaliasを避けるabstract座標を使う。PS1 RAMを選んだものではなく、nativeへの書込みもない。実helper本体、native cycle/interrupt、実HP/資源commitの証明ではない。

## 次に必要な構造上の判断

現候補は起動不可。次に検討するなら、同じ圧縮の追加試行より、通常damageへどの構造を認めるかの判断が必要。以下は**未調査の選択肢**であり、実アドレス・空き容量・配置候補を示していない。

1. 通常damage用code/data容量を明示的に増やす構造。元の5callerとhelper ABI、branch/jump到達範囲、loader/媒体上の保持、他consumer・stateとの非衝突、fallbackおよびsave/load中の所有を別途証明する必要がある。今回その配置探索はしていない。
2. 依頼済み武器改造除外によって不要化を証明できた処理がある場合の役割再整理。計算だけでなくmenu/cost/display、共有helper、全caller・データconsumer、fallbackへの影響を調べ、本当に不要な範囲だけを廃止できる根拠が先に必要。現在は不要領域も再利用可能容量も特定していない。

どちらも新たな対象範囲と必要保証を合意してから調べる事項。停止中TIM/parser/helper配置/native skipへ自動的に繋げない。予測・当否は次段階であり、この判断と混ぜない。

## 再現・保存

PHASE65_PRIVATEに許可済みprivate input root、PHASE65_REPOにrepo rootを明示する。既存gm-diagnostic-gateとlive-stat-adapterの自作host部品を読み取りで再利用する。入力はpinned EXE/ROMと既存battle24 RAM。原bytesやRAM imageを成果へコピーしない。

このdirectoryで:
- python -B -m unittest -v test_source_stats test_candidate
- python -O -B -m unittest -v test_source_stats test_candidate
- python -B generate_candidate.py
- python -B host_validation.py

公開validationは詳細case列を除いた集約。前2336B案は変更せず、新しいdirectoryに自作code・test・README・集約のみを保存した。
