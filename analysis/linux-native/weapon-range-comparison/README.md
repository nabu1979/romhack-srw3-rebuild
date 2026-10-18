# 武器の射程・弾数・基本EN: 既知5組の静的比較

2026-10-18。所有するSFC原本と現在のUI統合版BOOTを読み取った、新規・独立の小さい比較。
ゲーム、原CPU、Redux、旧解析programは実行していない。原本・save・runtime・GitHubへの書込みは0。

## 結論と現在の方針

**射程・EN/弾数・属性/使用制限を含めSFC準拠とする方針は、今回本人が決定済み。**
登場level・移動/行動制約も含む現行のLinux移植要件に従う。
根拠は本人message `1792319171` の「うん、決まってなかったよね。SFCのゲーム性を保持するなら、それらもSFC準拠にしないとね」。
以前の `COMBAT_PORT_SCOPE.md` / `COMBAT_INPUT_WORKLIST.md` の「未決」は、この決定以前の記録である。
現在未完了なのは個別の意味対応と実装・統合確認であり、SFC準拠の方針を再質問する必要はない。

既知の同一武器5組では、**base威力・射程上限field・基本弾数・基本ENは既に両版で一致**した。
ただし、使用資格・移動後可否・最小距離・特殊処理・全体の資源確定が同じとは証明していない。
この結果は「射程を変える必要がない」「SFC準拠の実装が完成した」という判定ではない。

## 現物で照合した5組

|機体 / 武器|SFC unit/weapon|PS1 unit/weapon|base威力 SFC/PS1|SFC上限field|PS1下限/上限field|基本弾数 SFC/PS1|基本EN SFC/PS1|
|---|---|---|---|---:|---|---|---|
|ガンダム / ビームサーベル|39/52|1/1|400/400|1|1/1|0/0、双方この弾数経路は非管理|0/0|
|ガンダム / ビームライフル|39/56|1/2|550/550|4|1/4|10/10|0/0|
|ガンダム / バルカン|39/362|1/3|300/300|1|1/1|5/5|0/0|
|GM / ビームスプレーガン|115/178|211/784|420/420|3|1/3|8/8|0/0|
|ドラッツェ / ビームサーベル|135/51|224/825|350/350|1|1/1|0/0、双方この弾数経路は非管理|0/0|

名前だけによる全同名武器の統合はしない。SFCサーベル52と51は違うrecordで、base威力も400/350。
既得の名前＋搭載対応を用い、今回も5組すべてで終端込み名前hashと実搭載を確認した。
3機体ずつの搭載listを上限付きで終端まで走査し、対象の重複・条件付きentryを拒否した。
PS1側のドラッツェslot1とSFC slot0、弾数group番号の違いも保持する。

## 射程をどこまで読めたか

- SFC: record+4は既得通常対象候補経路の距離上限。5件ともrecord0 bit80がclearで、既知の通常候補分岐側に属する。
  既得のcallee/helper/cache-copy5範囲のhashを今回の原本で再照合した。
- PS1 UI: builder `800B8750..800B8764` はrecord+9/+0Aをeffective robot+`3D/3E+20×slot`へ複写する。
  武器selector `8007C4E8..8007C50C` は距離map由来のr14が下限未満、または上限超なら候補を除外する。
  境界はinclusiveである。load-delayのnopとbranch-delayのnopを含め16命令を新たに照合した。
- PS1の距離map生成全体、特殊bonusによる他writer、全selectorは今回検証していない。
- SFCの当該通常枝に明示的な最小距離checkがないことから、最小射程を0や1へ決め付けない。
  自機除外・対象関係・座標の合法範囲等を含む全条件は別。JSONのSFC最小距離はnullのままとした。

従って、表の1/4等は静的な距離制限fieldの比較であり、全map・全状態での攻撃可能マスの同値ではない。
名称の字形照合や原CPU試験を今回やり直したわけでもない。

## 同じ弾数・基本ENでも残る違い

既得のconsumer根拠を今回のSFC/UI入力でhash再照合した。以下は局所経路の意味である。

- SFCは装備wordのgroup0..7を弾数管理し、8以上は迂回。PS1は別byteのgroup0が非管理、非0はgroup−1へmapする。武器slotと弾数管理slotは別物。
- SFCの現在弾数255は遅延初期化sentinel。確認したPS1減算helperでは通常のbyte値として扱う。
- 局所減算を人工的に弾数0へ適用すると、SFCは0維持、PS1は255へwrapする。通常プレイで0発のまま攻撃できる証明ではなく、不具合や採用挙動の認定もしない。
- 基本EN0でも防御側の特殊効果等による追加消費は別にある。基本ENと戦闘全体の総消費を同一視しない。
- PS1の既知commitは弾数helperへEN抑止bitを付け、別途descriptor由来のENを減らす。単純にSFCの消費を追加すると二重消費になる可能性がある。
- 5件のSFC別閾値record+9、PS1資格候補record+10hexは全0だが、全使用資格が無いという意味ではない。移動後可否・全気力/特殊資格は未閉鎖。

### 使用制限を省略できない具体例（既得資料）

[冷凍ビームの既得比較](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/run46-profile-gate/README.md)では、
同名武器の基本ENは両版5でも、SFC武器34の対象maskは確認済みの敵区分と交差しない。
カテゴリーを保って接近しても対象maskで拒否される条件付き静的結論があり、資格を飛ばしたdamage252/157は自然戦闘の期待値には採用されなかった。
この既得結果を今回の新しいゲーム観測と数えない。PS1場面を残したままSFCゲーム性を移すには、数字だけでなく対象判定も合わせる必要がある。

## この結果から次へ渡す境界

1. 既知5組は上限・基本資源値の差し替え自体による数値差がない。全武器で一致するとは拡張しない。
2. 射程/移動後可否/対象・特殊資格を、表示・選択・予測・反撃AIで同じSFC規則へ結ぶ作業は未実装。
3. 弾数group、現在値、初期化、消費の一回確定とsave/loadを対応させる。値の一致を状態形式の互換性としない。
4. SFCに直接対応しないPS1固有の機体/武器/配置条件は、創作して埋めず具体的な差と影響を本人へ相談する。
5. 現在の固定core試作はSFC由来の能力・base-only威力を計算へ渡した限定段階。射程・全使用規則の統合成功とは別に扱う。

## 検証・再現

- SFC SHA-256: `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`
- UI BOOT SHA-256: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`
- 新規独立parser、stdlibのみ。既存解析programをimport/起動しない。
- 5組の名前hash・搭載・少量field、既存consumer21範囲hash、PS1射程16命令gateがすべて成功。
- 11 synthetic parser testsを通常Pythonと`-O`で各PASS。原CPUの11試験ではない。
- 再抽出結果は同一。前後の原入力hashは不変。公開物に原binary、全表、font、RAM、saveは含まない。

```sh
python3 -B compare.py --sfc /path/to/owned.sfc --ps1-ui /path/to/owned-ui-boot \
  --output /absolute/path/to/weapon-range-comparison/new-result.json
python3 -B -m unittest -v test_compare
python3 -O -B -m unittest -v test_compare
```

出力はこのdirectory直下の新規JSONだけ。既存fileを上書きせず、未知hash・未対応ID・欠落/重複mount・条件付きlistを拒否する。
根拠blobとリンクは `source_provenance.json`、現物結果は `evidence.json`、検証集計は `validation.json`。
