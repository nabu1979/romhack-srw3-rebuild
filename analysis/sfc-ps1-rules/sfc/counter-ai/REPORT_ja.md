# SFC反撃AIの防御/回避判断: 直感・装甲・HPの限定検証

## 結論

提供ROMの `$02D69E–02D6D5` は、次の順で防御/回避を選ぶ。原命令の独立bsnes試験34/34で確認した。

1. `ceil(core_damage / 2) >= current_HP` なら回避。
2. そうでなければ `raw_intuition >= armor_raw × 5` なら回避。
3. それ以外は防御。

比較されるのはpilot record +`$0A`から来る静的能力のWRAM `$1906,Y`。既存の具体byte解析で「直感」と呼ばれる値であり、成長能力の「反応」 `$1A06,Y` を直接比較してはいない。

集中相当のstatus bit `$0400` は命中/回避のcoreで直感に+50を加えるが、この選択routineはそのbitや補正済み値を読まず、raw直感を読む。選択自体が変わらなくても、集中相当flagによる命中/回避率の改善は別に働く。「集中が無効」と解釈してはいけない。

また、致死判断は切上げ半分、選択後の防御damageは切捨て半分であり、奇数damageの境界に差がある。

## 1. 同定と確度

入力ROM SHA-256:
`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`

### ROMと独立実行で確定

- choice入口: CPU `$02D69E` / file `$01569E`。
- policy dispatchを含む入口: CPU `$02D666` / file `$015666`。
- HP読取: `$1806,Y`（u16）。`$02D6A1`のLSR、`$02D6A2`のADC #0で切上げ半分を作る。
- raw装甲: `$1A87,Y & $FF`。ASL、ASL、ADCで5倍。
- 比較能力: `$1906,Y & $FF`。CMP後のBCSで同値も回避。
- 防御: `$0E92` をLSRし、action flag `$0E84`へ `$0100` を立てる。
- 回避: `$0E96` をLSRし、action flag `$0E84`へ `$0200` を立てる。

M/X16、DPR/DBRは通常のlow-WRAM mirrorを参照する状態を使用。通常callerはこの時点で `$0E96`上位byteを0にしており、本modelは0〜255のworking hit値を対象とする。

### 名称の根拠と残る制限

[既存の具体byte変更記録](https://w.atwiki.jp/kotan2132/pages/13.html)はアムロの同一record/pointerを示し、+`$0A`のC8を直感、+`$10`の3Cを反応とする。提供ROMのload consumerも、それぞれ `$1906` と `$1A06` へ対応する。したがって「直感/反応」のoffset上の混同は解消できる。今回ゲーム画面でラベルを描画して再確認したわけではない。

status bit `$0400`を「集中相当」と呼ぶのは、精神処理jump tableのindex12が `$02EA21` へ入り、このbitを立てること、命中/回避準備がこのbitで直感に50加算すること、既存解析者の集中説明と一致することに基づく。bitの処理はROM確定、UI名称との対応は高確度同定として区別する。

## 2. 装甲閾値

致死guardを通過するHPがある場合、防御条件は `armor_raw × 5 > raw_intuition`。

装甲の10倍scaleで表すと `armor_scaled > 2 × raw_intuition`。装甲rawが整数であることを含む最小値は `10 × (floor(raw_intuition / 5) + 1)`。

| raw直感 | 装甲raw | 10倍scale | 選択 |
|---:|---:|---:|---|
| 199 | 40 | 400 | 防御 |
| 200 | 40 | 400 | 回避 |
| 200 | 41 | 410 | 防御 |
| 204 | 41 | 410 | 防御 |
| 205 | 41 | 410 | 回避 |
| 205 | 42 | 420 | 防御 |

「装甲350以上」という一律閾値ではない。また、`2×直感+10`を常に必要装甲とする書き方は、直感が5の倍数でない場合には厳密でない。

## 3. HP判断の丸めと使用値

判断に使うdamageは `$0EE7` のcore予測値。実際に半減する作業値は `$0E92`。通常callerではcore直後にコピーされるが、異なるaddressであり同一値を前提にした抽象化は避けた。

- core damage200、HP100: ceil100 >=100なので回避。
- core damage200、HP101: guardを通過し、装甲/直感比較へ。
- core damage201、HP101: ceil101 >=101なので回避。
- core damage201、HP102: guardを通過。防御選択後のdamageはfloor100。

したがってdamage201/HP101の例では、実際に防御したならHP1が残る計算でも回避を選ぶ。この局所的な保守的判定は原命令どおりであり、再構成時にfloorへ揃えて「修正」すると挙動が変わる。

core予測値には前phaseで同定した反応/操縦・装甲・気力・地形などが既に反映される。反応を変えるとcore damageを通じてHP guardへ間接的に影響し得る。「反応はゲーム上まったく関係ない」という意味ではない。

## 4. 集中相当flagと順序

- `$02EA21–EA31` は精神処理index12で `$1386,Y`のbit `$0400`を立てる。続く共通処理はSPを消費する。この範囲は `$1906,Y` を書き換えない。
- `$009B7A–9B94`、`$009C28–9C42` はそのbitで直感に50を加え、255飽和後に命中/回避基礎値へ足す。
- `$02D6B8` の選択処理は `$1906,Y`を直接読み、flagや上記の補正済み中間値を使わない。
- bsnesで装甲raw41、直感200、十分なHPを固定し、bit0400 off/on、反応0/255を組み合わせても全て防御となった。補正済み直感250を比較しているなら回避になるため、この差を判別できるfixtureである。

通常の呼出順は、core計算→`$02D666`の行動選択→`$02DA6C`の命中側特殊処理と当否判定→命中後のcritical/damage処理。必中・ひらめき相当の0/100上書きなどは当否slice側にあり、今回の行動選択の後に実行される。精神全種と全modifierの相互作用は今回の対象外。

[2025-09-01の解析記事](https://www.retrogamelaboratory.com/2025/09/3.html)の反応比較、[09-06の記事](https://www.retrogamelaboratory.com/2025/09/3_028625193.html)の集中補正込みという説明は、この提供ROMの直接consumerとは一致しない。ゲームrevisionや改造版の違いを検証したわけではなく、両記事の全体を否定するものではない。

## 5. この選択へ入るpolicy条件

`$02D666`は `$0ED5`のwordにBITする。これはpacked状態の配置により、defender status `$1386,Y`のpolicy bits `$C0`をN/Vとして参照する。

| policy bits | 防御/回避choiceへの条件 |
|---|---|
| `$C0` | 無条件 |
| `$80` | current_HP <= floor(maximum_HP/2) |
| `$40` | core_damage >= current_HP |
| `$00` | 別のweapon AIへ進む |

条件を満たさないと別のAI入口へ進むことだけ確認した。weapon選択の内容は追っていない。4つのpolicyと画面の命令名の完全な対応表も今回のUI検証範囲外である。

## 6. 独立bsnes試験と再現

34ケース。装甲/直感の同値境界、HPの偶数/奇数・ceil境界、0/65535の幅境界、命中0/100/255、focus相当flag、反応の異値、policy分岐、予測damageと作業damageの別入力を含む。人工的な境界入力であり、全てが実ゲームの生存ユニットで到達可能という意味ではない。

既存frontend、1CPU、10frames、observer off、自作SMP loop。元 `$02D666–02D6D5` はbyte不変。別weapon AIへ進む3つの入口だけを私有fixture内でreturn stubに置き換え、範囲外へ進めない。元ROM・セーブは変更していない。

```sh
python3 counter-ai/build_and_run.py \
  --rom /path/to/owned-srw3.sfc \
  --frontend /path/to/existing-game-probe \
  --work-dir /path/to/private-counter-fixture \
  --results counter-ai/bsnes_results.json
(cd counter-ai && python3 -m unittest -v test_counter_rules)
```

既存frontendのbuild前提は[再現入口](../REPRODUCTION.md)。本folderの自作code・数値JSON・report・logのみ公開可能。`private-bsnes/`はROM/state/WRAM/PPMを含むため全て除外する。
