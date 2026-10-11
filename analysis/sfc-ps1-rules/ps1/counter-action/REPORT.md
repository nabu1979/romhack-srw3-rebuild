# SLPS-02530: 防御/回避選択と命中・damage consumer

## 結論と再構成の接続候補

**通常防御は action `FC`、通常回避は `FD`、反撃不能は `FB`。** 原表示 consumer と font 字形で確定した。自動選択核は **`8007C654`**、その前段 policy/武器選択は **`80093C88`**。明示指定を受ける別入口は **`80093BC4`** である。

SFC 正本の `ceil(coreDamage/2)<HP && armorRaw*5>rawIntuition` を復元する際の接続候補は次の3層に分かれる。改造は未実装。

1. **判断核 `8007C654`**: 戻り値 `FC/FD` の規約を保ち、SFC の選択式に置き換える候補。
2. **入力 adapter**: SFC 互換の coreDamage、currentHP、raw armor、raw intuition を渡す必要がある。PS1 の運動性/回避能力を raw intuition と読み替える根拠はない。PS1 が現在使う「既に半減済みの予測値」を SFC の coreDamage の代わりに使ってはならない。
3. **policy 入口 `80093C88`**: どの状況で判断核へ入り、どの状況で武器選択を優先するかは別層。SFC の policy 条件との一致は未比較なので、判断核だけで AI 全体が SFC 同一になるとは言えない。

後続の[policy入口比較](../counter-policy/REPORT.md)で、主分岐のlevel条件とno-weapon fallbackを追加確認した。全武器AIの検証とは区別する。

**実際の通常防御 damage が floor(/2) である点は SFC と共通。これを ceil へ変える理由はない。** SFC の ceil は選択時の致死予測だけである。SFC 根拠は `sfc/counter-ai/REPORT_ja.md` と原命令 bsnes 34 cases。

対象 EXE SHA256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。全アドレスはこの入力の RAM address。原 EXE/disc/save 不変。

## 1. action の意味と producer

`8013C0AC` は両者の action 配列。相手指定枠は `8013C0AD`。通常の武器 slot と特別値が同じ byte に入る。

|値|原表示|nested label address|
|---|---|---|
|FD / −3|回避|800198A9|
|FC / −4|防御|800198AE|
|FB / −5|反撃不能|800198B3|

`8009B248` は action が FB..FD のとき、`rel([80018D34],7)` をさらに `255-action` で引き、`80072ACC` へ表示文字列を渡す。原 font の該当 glyph を私有 preview で視認した。近隣の2項目は「反撃開始」「武器」。全 text/font dump は公開しない。

- Bytecode dispatcher `800934F4` の table `80122760`、subopcode **2 → 80093BC4**。command pointer `[8013BF78]+1` が FC/FD なら、その値を `8013C0AD` へ直接保存。判断核 `8007C654` を通らない。他の引数では menu の選択 weapon を保存する。
- 同 subopcode **3 → 80093C88**。武器選択 `8007C33C` と、防御/回避選択 `8007C654` を状況に応じて呼ぶ。`8007C33C` は適当な武器が決まらなければ FB を返す。
- Menu builder `8009B76C` は「反撃開始/武器/回避/防御」を描画し、表示行→選択値を `80152660` へ保存する。武器行が省略される条件もある。
- Runtime UI table は **8015C640**。slot10→表示 `8009B248`、slot11→menu `8009B76C` が `80087390..800873A4` の LUI/ADDIU/SW で組み立てられ、`8006B8E8..8006B910` の JALR dispatcher が呼ぶ。
- Cursor helper `8006AE90` は `5001 | (semantic_choice<<1)` を返す。

したがって、選択 UI と明示指定入口、別の自動入口が存在することは確定。**実 controller 入力→menu branch→subopcode2 の全経路、および全プレイヤー/敵 AI の入口条件は今回未実行・未証明。** 「manual 経路をすべて実行した」とは扱わない。

## 2. PS1 の自動選択式

`8007C654(attacker,defender,weaponSlot)` は次を計算する。

- A = `8007B17C(attacker|80, defender, weaponSlot)` の戻り値
- D = `8007B598(attacker|80, defender, weaponSlot)` の戻り値
- H = `u16([8013BD2C]+16)`、この context の effective robot 現在 HP

```
if D < H and (A >= 76 or (A >= 65 and floor(100*D/H) < 71)):
    return FC  # 防御
return FD      # 回避
```

A は回避を想定した命中値、D は防御を想定して半減した基礎 damage 値。ただし D の関数にはその後の最小10・最大65000 clamp や特殊条件もあるため、全ての入力で単純な `floor(baseDamage/2)` と同一とは限らない。後段の魂/熱血/critical/barrier を含む完成 damage でもない。

`8007C654` の direct callers は `80093F48/80093FE8/80094098/80094138/80094154`。全て自動入口 `80093C88` の内部にある。間接 caller の不存在まで証明したものではない。

SFC との局所差の例: core201、HP101の場合、SFCはceil101>=HPで回避する。PS1の判断核に D100、A76、H101が渡るなら防御する。SFC と PS1 の能力項目全体が同じという仮定なしに、判断境界の差を示す例である。

## 3. 回避 → 命中補正

戦闘結果組立 `8009510C` は defender action == FD の場合、`8009518C` で **attacker ID 引数**へ bit80 を加えて `8007B17C` を呼ぶ。画面の命中予測 `8009B248` も同じ条件を使う。

Hit routine は `8007B184` で bit80 を S6 へ分離し、attacker index 自体は `&7F`。末尾は次の順序。

1. raw hit が負なら0
2. 攪乱 field が立つと floor(/2)
3. 引数 bit80 が立つと floor(/2) (`8007B534..8007B53C`)
4. 最大100へ clamp
5. 必中 field は100へ上書き

したがって **回避は「通常画面で表示された命中率の半分」ではない**。

|half前 raw hit|通常|回避|
|---:|---:|---:|
|99|99|49|
|130|100|65|
|152|100|76|
|201|100|100|

精神名とbitの対応は、既存[PS1調査 §6](../REPORT.md#6-命中計算-0x8007b17c)で `UNIT_WORK` debug文字列とload/shift consumerを照合済み（80078420/80078460/8007852C/800785A0）。

必中はこの末尾で100へ上書きされる。ひらめきは routine 前半で0を返す別経路であり、今回の末尾 runtime fixture に含めていない。

bit80 は汎用「防御 state bit」ではない。**hit routine の引数としては回避半減、base damage routine の引数としては半減予測**という別の用途で使われる。また base damage の第2引数 bit80 は別対象への参照切替であり、防御選択とは別物。

## 4. 防御 → damage 補正

通常の別対象リンクがない場合 (`800817EC` 戻り値 FF)、`8009426C` が defender action FC を result flags `[5:4]=2` (`&30=20`) へ、FD を同 field=3 (`&30=30`) へ写す (`80094584..80094670`)。

`8009510C` は基礎 damage を通常引数で計算した後、魂×3 / 熱血×2、critical×15/10を処理し、**`80095304..80095314` で `flags&30==20` の場合に logical shift right 1**。その後にbarrier、他の半減・回避特性、てかげん、残HP cap 等が続く。

- 通常防御で201→100となる floor 半減は原命令で確定。
- AI予測の半減は別地点 `8007BACC..8007BADC` にある。actual damage のこのshiftと取り違えない。
- 別対象リンクがある場合、FC/FDを共に result field=3へ変換する分岐がある。この関連機構のゲーム上の意味は今回未同定。通常防御の説明を全特殊ケースへ拡張しない。
- SFCの実防御もfloor半減。判断用ceilと実damage用floorを統一する「修正」は不要。

## 5. 検証と限界

- 原 display/producer 命令 assertions **53/53**、subdispatch 2 slots、font pointer、短label5件を確認。
- 原計算/伝達 consumer 命令 assertions **40/40**。
- 独立 Redux/OpenBIOS fixture: 元 **8007C69C..8007C72C** を96境界入力で実行。65/76、70/71%、HP同値、0HP、幅境界を含む。
- 同 fixture: 元 **8007B500..8007B594** を128入力で実行。odd rounding、cap順、回避・攪乱・必中の組合せを含む。
- **224/224一致**。HP/spirit入力、guard、stack復元も一致。全元 EXE payload は byte 不変。入力を準備する独自harnessは80160000以降、retail entry未実行、元callee差替えなし。
- 自作Pythonモデル **15/15 tests**。同モデルで224観測値を再照合して一致。
- 実行0.82秒、RSS217620KiB。Ghidra2回は1CPU/heap384MiB、12.2秒/10.8秒。最初の部分entry誤りを2回目の正しい93C88 entryで訂正し、誤entry decompileは証拠に用いない。

Runtimeは限定された2つの末尾 block の実行であり、完全なhit/damage関数、全自動入口、実戦闘UI、全AIの動作検証ではない。防御damage shiftは今回static gateと自作model検査であり、このshiftを元CPUで直接観測したと主張しない。

## 再現・公開範囲

```sh
python scripts/test_counter_rules.py
python scripts/verify_runtime.py runtime/results/runtime.json
python scripts/inspect_counter_consumers.py /private/boot.exe ../scripts > consumer-evidence.json
python scripts/verify_action_labels.py /private/boot.exe ../scripts --output action-label-evidence.json
python runtime/build_probe.py /private/boot.exe runtime/private
python runtime/run_probe.py --redux-root /path/to/approved/redux/squashfs-root
```

`run_probe.py` は既存結果の誤上書きを防ぐため、runtime/results/runtime.json がある場合は停止する。再実行は成果物の作業コピーで旧結果を別名保存してから行う。承認済み既存 Redux/OpenBIOS のみを使う。

公開可能ファイルは `publication_manifest.json` の allowlist に限定。private fixture EXE、元 EXE、Ghidra project/decompile、font bitmap、glyph PNG、save、runtime home/state は含めない。公開結果は自作code・少量名称/数値・synthetic trace・offset/hashのみ。
