# アムロ／ガンダム／3武器の宇宙適応表

2026-10-13。本人提供の正本を再取得し、既得の固定能力テーブル形式で選択12値を読み取った。新しい原命令の解析、RAM観測、ゲーム実行は行っていない。保留中のTIM/parser・native skip配置を再開する作業ではない。

## 結果

|対象|SFC 宇宙slot1|PS1単品 宇宙slot3|
|---|---|---|
|アムロ|pilot3: rank7|pilot151/181/10: いずれもrank4|
|ガンダム|unit39: rank7|robot1: rank4|
|両者の合成係数|30+5×(7+7) = **100%**|rank平均4 → **120%**|
|ビームサーベル|weapon52: rank7 →100%|weapon1: rank3 →100%|
|ビームライフル|weapon56: rank7 →100%|weapon2: rank3 →100%|
|バルカン|weapon362: rank7 →100%|weapon3: rank3 →100%|

選択3武器は両版のガンダム搭載listのslot0/1/2に各1件で一致した。名前とID対応、宇宙slotの意味は既得資料に基づく。今回の再抽出で文字やUIの意味まで新たに証明したわけではない。

SFCは3bit rankの**和**、PS1は一方が0なら0、それ以外は整数平均から別の係数表を使う。各rankの数字や同じ表示文字を版間でコピーしない。PS1同名pilot10は基本能力が0という既得結果でも、今回の宇宙rankは4だった。宇宙適応では151/181/10の稼働variantを選べない。

## 以前の人工100入力との違い

[以前のL8ライフル純計算fixture](../amuro-pure-fixture/README.md)は係数100を明示した人工入力だった。今回、アムロ＋ガンダムと3武器に限り、**宇宙が選択された場合の固定表由来係数も100**だと確認できた。

旧L8ライフル対称fixtureの武器・攻撃・防御適応だけを今回の値へ置き換えると、準備値は完全に同じ。coreはdamage650/hit57、命中済み条件の最終damageは通常650・防御325・熱血1300・防御＋熱血650で変化しない。これは保存済み自作純計算modelの再計算であり、新しい原CPU実測ではない。

負対照としてPS1合成120をSFC式へ誤投入すると手計算core780になる。限定SFC modelは100超入力を拒否する。**780は実PS1戦闘のdamageではなく、誤った版間コピーの説明用値**。係数120だけから実damageが一律20%高いとはいえない。

L8、気力100、機体改造0、パーツ0、現在HP1500、tile/size係数100、命中済み・自然criticalなし等は依然として人工対照の条件。今回の固定表抽出は、実際のマップ・移動状態が宇宙slotを選んだこと、各武器の使用資格/消費や特殊補正を証明しない。SFC同ラベル宇宙tileの係数合意という既存の限定根拠は[terrain-semantics](../combat-boundary/live-adapter/terrain-semantics/README.md)を参照する。

## 再現と検査

このdirectoryで:

```sh
python space_table.py --rom /path/to/owned_exact.sfc --exe /path/to/owned_exact_boot.exe --output /tmp/space-evidence-new.json
python compare_fixture.py
python -m unittest -v test_space_table
python -O -m unittest -v test_space_table
```

抽出は先に全入力SHA-256を検査し、既同定IDだけを許す。field幅/境界・搭載ID/slotの重複・list終端を検査し、出力は新規fileのみ。通常と最適化実行の**24 host tests**が成功した。係数scaleの違い、0 rankの元の挙動、浮動小数/boolean、未知ID/slot/hash、隣接bit、搭載listの欠落/重複/条件付き/終端なしを含む。原入力で2回生成したJSONも全文一致した。

`source-pins.json` は既得の自作定義・入力資料7fileをcommit/blob/SHA-256固定する。`evidence.json` は12選択scalarと関連する小さな構造メタデータ、`comparison.json` は人工fixtureの純計算結果。原binary・素材・RAM・private URLは保存しない。入力hashは既存の[disc inventory](../../../../validation/ps1-tools/real-inputs/disc-inventory.json)とSFC正本hashに一致。復元に使用した工具は従来と同じDebian mame-tools/chdman0.276で、実行環境に不足していた公式依存libutf8proc3だけを作業用directoryへ展開した。Redux/Ghidra/BIOSの復元は不要だった。

## 確定できた境界と残り

- 閉じたもの: この12固定rank、両版の宇宙係数、選択3武器の搭載対応、旧人工100との数値比較。
- 技術的に残るもの: アムロvariantとlive slot、実環境の選択、状態/特殊能力、武器資格/消費、当否・乱数、flagsとHP以外の状態確定。既存shadow契約の自然出力拒否は解除しない。
- 本人仕様として残るもの: PS1配置の初期level/機体改造等をSFC能力へ渡す方針。今回の表確認で勝手に選ばない。武器改造全除外の確定方針は維持。

次の独立したデータ確認候補は、この3武器の既得分類・使用資格・消費fieldの対応。実行時の状態選択とは別の有限単位にできるかを先に確認する。今回これらを調べたとは扱わず、本単位は宇宙固定表で閉じる。
