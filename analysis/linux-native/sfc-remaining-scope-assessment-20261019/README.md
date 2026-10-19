# 残作業規模の評価（2026-10-19）

本人1792398583.148779の限定再開依頼に基づく評価。全完成へ自動継続する指示とはしない。前の停止記録は当時の経緯として保全する。

## 結論

残りは小さな仕上げではなく、固定戦闘で成立したSFC部品を通常プレイ全体へ広げる統合作業である。実現不能と判明した障壁はないが、全campaignの対象数と通常接続の未解明条件が残るため、完了日・工数・進捗率を出せる段階ではない。利用上限の残量・消費量も測定できない。

今回は新native build 1回（17 TU、455 object再利用）、通常操作試験1回run005だけを追加した。既存回帰を繰り返さず、追加の診断・修正・ゲーム試験には進んでいない。

## 今回の判断材料

v3の52ファイルと限定再開記録はcommit e69ad8af355cecbf49c8d43c8a29cb2a1b415bccへ保存・全文読戻し済み。停止時に保留した保存は本人の再開指示で解消した。

[run005](../sfc-production-ordinary-saber-native-run005/README.md)は通常CONTINUE、移動、手動サーベル選択、Startまで到達したが、selection/lineage検査でexit86となった。publication/completionは0で、通常1戦も次戦・戦闘後save/coldloadも達成していない。入力・元カードは不変。

既存sourceのlineageエラーには、VMのcaller stack/depth、命令前後の継続、push/pop、opcode、消去済みstack cell、operand advanceの複数条件が含まれる。現ログだけで一つには絞れない。必要な次の調査はこの有限範囲の元命令契約との照合であり、全gameの再解析ではない。ただし単純な機械的置換で済む根拠もない。

## 実装済み部品と残る合格条件

### 1. 人物・機体・武器・成長・地形

原版限定GM/DCの2 tupleに加え、第1話アムロ181/ガンダムの3武器の条件付きlookupとsource adapterがある。成長、装甲/限界の算術、戦闘入力・基本計算は単体・限定接続で検証した。

全campaign、乗換え、形態、同名variant、全武器搭載、初期levelから育成・保存への接続は未完成。ブライト/カイ等は根拠のある候補、マジンガー36/37はphase条件が残る。地形、parts、特殊状態を含め実scene/actor/mount/phaseから正しいSFC値を選び、PS1人物key・配置・visualを維持することが合格条件。tableのslot数を対応率の分母にしない。

根拠: [campaign mapping](../campaign-mapping-review/README.md)、[第1話対応](../scene1-actor-mapping/README.md)、[source adapter](../scene1-source-adapter/README.md)。

### 2. 射程・使用資格・消費・UI/AI

既知5武器組の上限field・基本弾数・基本ENは両版一致したが、最小距離・移動後攻撃・対象mask・気力・特殊資格・全地形の同値は未証明。弾数groupと255初期化、EN追加消費、HP/EN機体改造・価格・購入・保存も残る。

表示、選択、予測、敵AIが同じSFC資格判定を使い、資源を一回だけ確定することが合格条件。弾切れ・EN不足・移動後・不適合対象と正常系を保存復帰後にも確認する。PS1手動反撃は本人指定の例外として維持する。

根拠: [武器比較](../weapon-range-comparison/README.md)、[機体入力](../sfc-mech-input/README.md)、[成長](../sfc-growth-input/README.md)。

### 3. 通常戦闘・連戦・保存

固定fixtureと別の限定2戦/敵撃破試験、共有Sessionの固定戦闘、通常カードのcold CONTINUE→Save→別cold CONTINUEには成果がある。通常カード試験の戦闘publicationは0であり、統合済み連戦の証明ではない。

現v3の一戦限定はadapterのever_admittedだけではない。runtimeはepoch<=1、戦闘中epoch1/completed0を要求し、modelは満HP800/900、気力100、固定actor/武器、最大criticalでも非撃破を要求する。制約の単純解除では次戦にならない。

最小の次単位は、まず通常1戦を完走し、可能なら現v3のまま戦闘後Save/CONTINUEを確認すること。その後、新receiptから毎戦のtransactionを作り、同一Sessionのepoch/serialと結果公開一回性を保つ連戦版を別revisionで設計する。HP/気力/header変化、別actor・撃破が必要になれば別の対応範囲として明示する。

保存ではcard leaseの排他、旧receipt/cache失効、progress generation一回更新、ring巻戻しなしを確認する。cold bootは永続の次回seed予約から新Sessionを始め、CONTINUEはそのringを保つ方針である。保存時ringをカードへ復元する仕様を新たに追加しない。

根拠: [runtime v3](../sfc-production-ordinary-saber-runtime-v3/README.md)、[owner v3](../sfc-ordinary-saber-owner-v3/README.md)、[限定2戦](../sfc-owned-lethal-trial/README.md)、[カード基盤](../sfc-production-card-native-v1/README.md)。

### 4. 武器改造の完全除外

限定SFC戦闘はbase-only。6 direct reader、A9/1B〜1E、renderer58/59、費用/段階/関連row同期は研究済み。購入commit無操作候補は8人工caseまでで、本体常設・自然UI・保存往復は未完成。

敵味方stage0/非0がdamage・予測・AI・statusで同じbaseを使うこと、購入入口/preview/支払い/段階・増分・価格表示を一貫して除外すること、保存復帰で効力が復活せず機体改造・資金・他fieldを壊さないことが合格条件。

根拠: [除外合否](../../sfc-ps1-rules/integration/WEAPON_UPGRADE_EXCLUSION.md)、[既存検証](../../sfc-ps1-rules/integration/weapon-upgrade/REPORT.md)。

### 5. □省略

固定戦闘の単押し・結果・元commit一回・cleanup・次prompt復帰は確認した。HP短縮は予定40回/両側に対し20回/片側。単回3.6748→3.4607秒を安定した速度改善の証明にしない。

既存分類はsupport拒否までで、その内訳と左右は未特定。最新static auditには緩和根拠がなく、部分動作を保持して通常戦闘を優先した。今回追加診断はしない。

同じ統合binaryの通常/□で結果・ring・資源・commit・復帰が一致し、演出/音声の後片付けと次操作が正常であることが合格条件。両側短縮、対応戦闘拡大、実音声・controller・携帯実機は未完成。

根拠: [HP短縮](../visual-skip-hp-drain-v1/README.md)、[残るsupport条件](../visual-skip-hp-support-source-v1/README.md)。

## 推奨する次の判断単位

まず「通常1戦の接続契約を閉じる」を独立した小段階にする。その成功後に戦闘後保存、次に同じ組の次戦へ進む。全仕様はこの接続基盤とは別の対応データ・使用規則・UI/AIのまとまりとして見積もる。既存解析と試験を再利用し、全端末対応や全仕様を一度に進めない。これは要件縮小の採用ではなく、本人が次の作業量を判断するための推奨順序である。

今回の評価と保存を閉じた時点で次build/runには進まない。原本・元save・全以前の成果を保全し、私的利用・第三者notice・旧停止試験の境界を維持する。
