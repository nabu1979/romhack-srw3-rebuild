# SLPS-02530: 自動反撃 policy の4分類と SFC 条件の比較

## 結論

**PS1 の packed mode2 は「現在HPが最大HPの半分以下」ではない。** `80094074` が比較するのは2つの **pilot level (u8)** である。`+2` は raw/effective 両 debug 表示の ` level=%2d` と builder の byte コピーで直接同定した。

この結論は「同じ名前の方針が版間で HP から level へ変更された」という歴史的主張ではない。今回確定したのは、**両版に存在する4分類の原条件が異なること**。数値位置による比較であり、4つの UI 方針名の一対一対応は未証明。

SFC 復元には前成果の判断核 `8007C654` に加え、**policy 入口 `80093C88` の routing と no-weapon fallback** を検討する必要がある。改造は実装していない。

対象 EXE SHA256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。原本・disc・save は変更しない。SFC側の根拠は別成果 `sfc/counter-ai/REPORT_ja.md` / 原 `02D666` の34-case bsnes 検証。

## 1. PS1 packed policy と分岐

`base = [8013BD28] + 16 * byte[8013BFFD]` として、`80093E80..80093E94` が

```
mode = (u32(base) >> 31) | ((u32(base+4) & 1) << 1)
```

を作る。mode0/1/2/3の入口は `80094164 / 80093ED0 / 80093FF8 / 80094148`。

以下は共通前処理を通過した後の primary routing。choice は防御/回避の二択 helper `8007C654`、weapon は別 weapon selector `8007C33C` を指す。

- H: `u16([8013BD2C]+16)`、この context の現在HP
- D: `8007B598` の通常引数による基礎予測 damage。魂/熱血/critical後の完成 damage ではない
- A: `8007B17C` の通常引数による命中値
- L: local effective pilot `sp+1C0+2` の level
- C: global effective pilot `[8013BD30]+2` の level
- E: 下記の特殊 gate が通るか
- 致死予測条件 K = `(A != 0 && D >= H && E)`

|数値位置|PS1 の primary choice 条件|SFC `02D666` の primary choice 条件|
|---|---|---|
|0 / SFC00|なし。weaponへ|別 weapon AIへ|
|1 / SFC40|K|coreDamage >= currentHP|
|2 / SFC80|K **または L < C**|currentHP <= floor(maximumHP/2)|
|3 / SFCC0|常にchoiceへ|常にchoiceへ|

「最大HP/2の代わりにlevelだけ」という単純な置換でもない。PS1 mode2にはmode1と共通の致死条件 K もあり、levelが同値以上でも K が真ならchoiceへ入る。

E は通常1。攻撃 weapon effective field `+32 bit9` が立つと対象 robot を再構成し、その effective `+1A4 bit5` がclearのときのみ1とする (`80093E14..80093E5C`)。これらの特殊属性の名称はここで推定しない。

また、前処理には attacker `UNIT_WORK+8 bit24` による抑止や武器種による対象変更がある。この表を前処理無視で全状況へ適用してはならない。これらの全 gameplay 意味・シナリオ条件は今回対象外。

## 2. level field の直接根拠

- `80052020`: 原 ASCII format ` level=%2d\n`。
- raw PILOT_WORK は `[8013BD38] + 12*index + 2` を `80077C64` で読み、上記 format へ渡す (`80077C68/6C`)。
- builder `800B3E90` は `800B3F30/38` で raw `+2` を effective `+2` へコピー。
- effective MELT_PILOT_WORK の debug consumer は `sp+1C8` に同 builder で構築し、`800781D8` で `sp+1CA` を読み、同じ level format へ渡す (`800781DC/E0`)。
- 成長 helper `800B46C0` もこの値を使用し、level<2で加算0、その他はlevel−1項を積算する。名称の主根拠は成長推定ではなく、上記の原 debug label とデータフロー。

Policy の local pilot は `80093D00/04` で `sp+1C0` に構築される。比較は `80094068/6C/74/78` の `lbu/lbu/sltu/beq`。

```
local_effective_pilot.level < global_current_effective_pilot.level
```

が真ならchoiceへ、同値も含む偽ならweaponへ進む。攻守の具体的な対応は caller context を要するため、level比較の証明と script 上の役割証明を分ける。

### 限定script経路での攻守対応

原script `80011D00..80011D16` の22 bytesを局所確認した。

- `80011D00`: `82 03 02` により BFFD を current unit C13Cへコピー (`80088584/8C`)。
- `80011D03`: `90 03` が `8008BC98` を呼び、C13Cのunit+2からglobal robot、その+Fからglobal pilot `[BD30]` を構築。
- `80011D14`: `89 03` がpolicy入口を呼ぶ。

間のcommands/helperを確認した範囲で、current selection とglobal pilot ID/+2 levelが保持される。従って **このscript経路では L=attacker level、C=defender level** と結べる。全script経路、非同期engine動作、retail実行を保証するものではない。

global pilot全体が不変ではないことにも注意。途中の `800B81A4 → 800B8BE4` はglobal pilot+10を更新し得るが、ID/+2 levelは書き換えない。関連hit/damage/weapon helpers内のpilot buildersはstack上の一時構造を使用する。

Script spanのfile offsetは `2500`、SHA256は `757c6e3ad122057bfd6849ae1a33ff4da3d2a14a42b848bbae609ab8bbe4af2f`。公開するのはhashと少量のdecoded command情報だけで、script全体ではない。

## 3. weapon 失敗時の fallback も別

Primary 条件が偽でも、PS1 mode1/2では直ちに終了しない。

1. `8007C33C` を現在の army 条件に応じた第3引数で呼ぶ。
2. FB（反撃不能）なら第3引数0で再試行。
3. mode1/2 は両方FBならchoice `8007C654` へ進む。
4. mode0は両方FBならFBを維持する。

mode1のfallback choice callは `80093FE8`、mode2は `80094138`。mode0の2回目weapon callは `800941C0` からaction保存 `800941C8` へ続く。**選択できる武器を実際に評価した試験ではなく、原callerの制御フローの確認**。

SFCでは primary 条件不成立時に別 weapon AIへ進むことが確定しているが、その先の同等 fallback まで今回比較していない。

## 4. 条件差を区別する小例

以下は共通の数字を与えた人工入力であり、実ユニットの能力項目が版間で同じという仮定ではない。D99、H100、A>0、E=1の場合:

|入力|PS1 mode2|SFC80|
|---|---|---|
|L10/C11、最大HP100|choiceへ|weaponへ|
|L10/C10、最大HP1000|weaponへ|choiceへ|

PS1の局所枝で最大HP100↔1000だけを変えた **54組**は全て同じ出力。これは入力D/H/level等を固定した primary branch の観測であり、最大HPの変更がゲーム全体に影響しないという主張ではない。

## 5. 原byte移設 slice の限定 Redux 検証

108ケース、入力/guard不変、独立Python model再照合が全て一致。公開runtime scriptsの新しい作業copyからも再build/runし、観測JSONのbyte一致を確認した。1CPU、0.87秒、RSS217868KiB。

- Source `80093F0C..80093F30`（end-exclusive F34、10命令）を `80168000` へ byte 不変コピー。
- Source `80094034..8009407C`（end-exclusive4080、19命令）を `80168100` へ byte 不変コピー。
- 合計29命令には **J/JAL/JRやPC取得なし**。メモリ参照は固定 global addressまたは明示的SP相対。PCを使う5つの BEQ/BNE は、元 displacement とdelay NOPを保持する。
- 5 branch の target はcopy内部、または元と同じ相対offsetの停止adapter。choice側で1、weapon側で0を返す自作 `ORI/JR/NOP` だけを置く。helper本体や武器AIへ進まない。
- 元EXE payload自体もfixture内でbyte不変。コピー元とコピー先の各slice一致、絶対コード転送不存在、5 branchの元/移設targetを `runtime/results/source-integrity.json` に保存。
- mode1/mode2のhit非zero後にDを受けた枝と、mode2のlevel-only入口を検証。mode2のzero-hitケースは元level-only入口相当へharnessが入る。zero-hit判定命令自体はstatic gateで確認。

したがって **元アドレスで80093C88全関数を実行した試験ではない**。前処理、命中/基礎damage計算callee、packed mode dispatch、mode0/3、weapon AI、全UI/シナリオの実行はしていない。mode0/3と前段条件は原命令gateで裏付ける。

原instruction gateはpolicy53件、level/subject87件、短label3件、dispatch pointer7件、script commands8件が一致。自作model14testsが通過。level verifierは公開配置へ移し、inspector_directory引数を指定して原EXEで再実行済み。

## 6. 再現と公開範囲

```sh
python scripts/test_policy_rules.py
python scripts/inspect_policy.py /private/boot.exe ../scripts > policy-evidence.json
python scripts/verify_level.py /private/boot.exe ../scripts --output level-evidence.json
python scripts/verify_runtime.py runtime/results/runtime.json
python runtime/build_probe.py /private/boot.exe runtime/private
python runtime/run_probe.py --redux-root /path/to/approved/redux/squashfs-root
```

`run_probe.py` は既存results/runtime.jsonがあると停止する。再実行は作業copyで旧結果を別名保存してから行う。新規softwareを導入せず、承認済みRedux/OpenBIOSを使用した。この単位ではGhidraを新規起動せず、前単位の限定decompileを元命令で再確認した。

公開は `publication_manifest.json` のallowlistだけ。元ROM/EXE、私有fixture、Ghidra project/decompile、画面/font、save/stateを含めない。名称/数値/offset/hashと自作sourceのみを保存する。
