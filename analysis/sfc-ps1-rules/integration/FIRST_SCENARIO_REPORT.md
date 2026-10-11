# 第1場面の配置・event・ID参照比較

2026-10-11。SFC版を内容の正本とし、PS1単品SLPS-02530との代表1場面だけを比較した。完成物はPS1必須、A/B/C方式は未選択。

## 結論

**同じ場面を維持するための変換単位は、map/地形、人物・機体登録、配置、event継続状態の少なくとも4つに分かれる。** アーカイブのbyteコピーや、配置座標への一律の平行移動だけでは今回の3人の宣言配置を一致させられない。一方、完全なscene converterが成立したという結果ではない。

- SFC初期場面はcold resetとtitle choiceからinternal index 0へ至る静的経路を確認した。PS1はselector 1のarchiveと、既存の自然起動第1話traceを照合した。
- SFCのmap/deployment/event pointerは別table。PS1もscenario selector、map番号、inner entry、roster登録と既存roster配置は別契約だった。
- アムロ、ブライト、カイの名前と宣言配置を対応付けた。PS1の機体登録はC7のconsumerに合う候補であり、entry2から候補までの命令境界・到達経路は未確定。通常root→entry4も未追跡。
- 新しいゲーム実行はしていない。既存traceのwriter回数はroutine到達の補強に用い、個々のrecordの実行やcommand invocation数の証明とはしない。

## 1. 対応した人物と座標

|対象|SFC pilot / unit|PS1配置pilot key / C7候補robot|SFC座標|PS1宣言座標|差|
|---|---|---|---|---|---|
|アムロ / ガンダム|3 / 39|181 / 1|(5,17)|(6,20)|(+1,+3)|
|ブライト / ホワイトベース|18 / 176|152 / 52|(2,20)|(2,24)|(0,+4)|
|カイ / ガンキャノン|19 / 68|159 / 16|(3,17)|(4,22)|(+1,+5)|

名前は原pointer・辞書・fontの選択glyphを用いて確認した。全人物名や全scriptは復元・公開していない。PS1の181は今回の配置に符号化されたkeyであり、同名151/10と自動的に統合しない。SFCのアムロ原表記は「アムロ レイ」。

差分が3種類なので、**この3組に対する単一の平行移動は不成立**。その他の幾何変換まで不可能としたものではなく、地形対応や距離・射程・移動コストが同じという証明でもない。SFC体験を維持する場合、見栄えに合わせた配置だけでなく到達距離や地形の意味も対応させる必要がある。

SFCの11 roster登録、敵16配置、味方8配置＋carrier別座標を確認した。PS1のCA/02は16件生成、CA/01は9件の既存roster配置という静的宣言だった。既存traceではC7 pair-builderの特定writer各11回、CA/02 builderのwriter16回、CA/01 writer9回が記録されている。**件数一致は、11人・16体・9体が一対一で同じ内容だったとの確認ではない。** VM-PC/operandの記録がないため、C7候補や個別pilotの実行証明には不足する。

## 2. 変換単位と接続制約

|単位|SFCで確認した表現|PS1で確認した表現|内容維持に必要な対応|
|---|---|---|---|
|mapと地形|index 0、7-byte metadata、24×24有効範囲、64-tile backing pitch、独立圧縮stream|scenarioとは別のstate field、archive index 0、独立圧縮header|scenario/map番号を分離し、地形codeと移動・距離の意味を対応付ける|
|人物・機体登録|4-byte roster record: pilot/level/unit/flag|12-byte pilot roster、30-byte robot roster、C7候補の結合引数|pilot key・roster slot・unit IDを別の名前空間として対応付ける|
|配置|敵8-byte、味方3-byte、carrierは別2-byte座標|CA/02の12-byte生成、CA/01の4-byte配置、上位mode bits|座標とmodeを分離し、既存rosterを作ってから参照する契約を保つ|
|event継続|4本のevent pointer、flag、actor/text参照、yield後PCを保存|自己相対entry、E9で次PCを保存、common-script call/return|flag番号・actor参照・continuationを変換し、呼出しと再開順序を保つ|

SFC mapは限定decoder modelで4,096 bytesを復号し、24×24の有効領域を確認した。原decoderのCPU実行照合はしていない。PS1 mapはheaderの12 bytesだけを復号し、原consumerがx/y境界値として読む26/27を確認した。**26×27という寸法は未確定**。countとinclusive最大座標の規約が残り、両版map寸法やterrain topologyの完全比較には用いない。

PS1 archiveの外側8-byte pairと内側4-byte entryは、それぞれ自分のfield位置を基準とする相対pointer。内側tableは非単調でentry aliasもある。CA/02 recordにもfield自身に相対的なs16参照がある。単にデータを伸縮して後方を移すだけでは参照が壊れる。

SFCではpilot3がroster→配置→scene固有eventのspeaker参照へ接続した。scene eventのflag128、yieldと次PC保存も確認した。PS1では配置pilot keyのroster lookupと、E9の保存・common-script呼出しまでを確認したが、speaker/portrait crosswalkや全event分岐は未同定。保存データへ新しい状態を持ち込む場合には、前段で確認したsave/state契約との接続が別途必要になる。

## 3. A/B/C方式比較への影響

- **A: 既存PS1処理の個別変更。** 数表だけでなくscenario生成・配置・VM参照・map意味の対応が必要になる。既存の相対pointerと継続契約を保てるかが条件。今回でAを否定したわけではない。
- **B: 既存表示演出＋SFC互換logic。** SFC側を内容の正本にできても、既存roster/state/配置/表示へ渡すadapterとevent再開の所有者を定める必要がある。旧HP検証の局所合格をscenario全体のhandoffへ拡張できない。
- **C: PS1上の別実装。** 旧VMのbyte表現をそのまま維持する義務はないが、SFCのevent・flag・人物参照・地形を読み替える仕事は残る。PS1資源制約、表示asset利用、save設計の成立は未証明。

今回除外できるのは「原データのコピーだけ」「3人の配置を一律平行移動だけで一致させる」「ID/roster slotを同一番号空間とみなす」「全eventを単純な順次列として扱う」という単純化である。方式の採用、全工数、人日、安全な追加RAMは決まっていない。

## 4. 終了条件と残る判断

代表1場面の変換単位・接続制約を示すという今回の条件は達成した。全scene互換性、全opcode、勝利/増援/分岐網羅を条件にして調査を広げない。

この場面比較を完了した時点では、通常戦闘で結果が既存表示へ渡るhandoffと切出し外の副作用が次の大きな未確認だった。その後の[通常戦闘1回の観測](../ps1/battle-handoff/REPORT.md)で、通常非撃墜・非吸収の攻撃/反撃について、結果→表示queue→表示HP→実HP確定の順を確認した。HP以外の副作用や全特殊経路は未証明のままである。C7到達やmap境界規約の残りは、scenario変換を実装する際の具体的gateとして保存する。本体変更や方式採用には進めていない。

本人が今すぐ決めなければ止まる新しい要件は生じていない。PS1必須・SFC正本・単品版第一候補は維持し、方式比較の次の根拠を揃えてから判断する。

## 根拠と再現

- [SFC初期場面の根拠・decoder・14 tests](../sfc/first-scenario/REPORT_ja.md)
- [PS1 selector 1の根拠・17 tests・既存trace照合](../ps1/first-scenario/REPORT.md)
- [比較JSON](first-scenario/comparison.json)、[自作比較器](first-scenario/compare_scene.py)、[7 tests](first-scenario/test_compare_scene.py)
- [前段の自然phase観測](../ps1/phase-trace/REPORT.md)、[方式比較全体](IMPLEMENTATION_COST_AND_GATES.md)

既存提供入力を正式経路で再取得し、前保存SHA-256と一致を確認した。CHDは同一固定版chdmanでverify成功。source/hash/数値と報告だけを保存し、原ROM/EXE/archive、font、地形行列、script全文、BIOS、card/snapshotは保存対象に含めない。
