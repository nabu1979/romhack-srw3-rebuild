# SLPS-02530: 名前から能力データへ戻れる最小照合入口

## 結果

機体・パイロット・武器の **能力 record ID → 実 UI consumer → 自己相対辞書 → 原 font bitmap** を接続した。SFC と PS1 の ID 一致を仮定せず、「ガンダム」「アムロ」「ビームライフル」の同名対象を拾える。

- 機体 ID 1 は **ガンダム**。HP 1500、EN 100、装甲 120、運動 32、限界 185、移動 6。
- パイロット ID **151 と 181** は双方 **アムロ＝レイ**。短名 ID 151 はアムロ。両 record の base selectors 0..6 は `[80,86,117,118,130,167,50]`、growth modes は `[5,5,5,0,5,0,2]`。
- 同ガンダムの武器 list 先頭 3 枠は **ビームサーベル 400 / ビームライフル 550 / バルカン 300**。数値は未改造 base power であり、最終ダメージではない。
- 同名の pilot ID 10 は base 7 項目がすべて 0。**表示名だけでは一意な roster / 年代 / portrait variant を決定できない。** ID 151 と 181 の能力・成長一致も、残りの属性や加入条件の同一性を意味しない。

EXE SHA256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。この入力のみが対象。RAM → EXE offset は `RAM - 0x80010000 + 0x800`。

## ID と名前の consumer

|種別|実 UI の ID 読出し / token 加算 / queue call|辞書 pointer → base|
|---|---|---|
|機体|`800992C4 / 800992CC / 800992D0`: effective robot +0 → `EF00 + ID`|`80120760 → 80120764`|
|pilot full|`8009936C / 80099374 / 80099378`: effective pilot +0 → `F100 + ID`|`8011F084 → 8011F088`|
|pilot short|`8009B59C / 8009B5A4 / 8009B5A8`: stack 内 effective pilot +0 → `F300 + ID`|`8011E150 → 8011E154`|
|武器|`8009A6CC / 8009A6D4 / 8009A6D8`: effective robot +2C+20×slot → `F500 + ID`|`8001C224 → 8001C228`|

Pilot profile の別 consumer `800B1564..800B1574` でも同じ full-name index を用いる。Queue `800718FC` は token の low byte / high byte を保存する。Dictionary expander `80070D00` は jump table `800105C4` の `high byte - EC` を選び、EF/F1/F3/F5 はそれぞれ `80070E24/80070E48/80070E6C/80070E90`。F0/F2/F4 は対応辞書の index +256、F6..FA は武器 index +256..1280。Resolver `800697BC` が `entry = base + 4×ID; result = entry + u32(entry)` を計算する。

**重要な誤読防止:** 能力 record 先頭の下位 9 bit を name ID と見なしてはならない。例: robot ID 2 の同 field は 4、pilot ID 151 の同 field は 152。実 UI が使うのは work/effective 構造から来る能力 table ID である。その record field の別の用途は今回未確定。

## ガンダムの武器への接続

Robot ID 1 record は `80021AF2`。`+2E` の 2-byte header の後、`+30/+34/+38` の各 4-byte entry が ID 1/2/3、slot 0/1/2、条件 flag `&C0=0` を持つ。

Parser `800B81A4` は entry 下位 11 bit を武器 ID、上位 5 bit を slot として取り、`800B83A4` で effective robot `+2C+20×slot` に保存し、`800B83AC` で stat builder `800B84B8` を呼ぶ。Stat builder と名前 UI はこの同じ ID を読む。

Weapon record `+3` の u16 は名前 index ではない。stat ID 1/2/3 でその field が 282/62/1280 でも、表示名には ID 1/2/3 が直接使われる。

## Glyph の裏付けと復号範囲

Menu initialization `80086F98 → 80086FC8`、別 menu `800A5E24 → 800A5E54` が `[80037FA0] = 80037FA4` を text object `80153798+24` へ設定する。Draw `8006F758` は `font + glyph_index×32` を参照する (`8006F7C0..C8`)。今回の文字は 8×16 narrow glyph、1 row の格納間隔は 2 bytes、先頭 byte の MSB から 8 pixels を読む。

Text renderer `800717A8..E4` は対象の単 byte glyph index をそのまま draw へ渡す。広い文字集合には EB..F5 prefix と追加 byte があるが、今回の decoder はそれを解釈せず明示的に拒否する。全テキスト codec ではない。

私有 preview で選択名に使う **18 字形**を実 font pixels と照合。`E3` は中黒でなく equals 記号であり、復号表記は **＝** とした。公開 JSON は各 glyph の住所と SHA256 のみを含み、font bitmap や preview は含まない。出力 glyph の Unicode は bitmap からの視認転写であり、元ゲームに Unicode 文字列があるという意味ではない。

## 確定・推定・未検証

- 確定: 対象入力の consumer 命令、自己相対解決、選択された名前 bytes、原 bitmap 字形、名前付き record の少量数値、ガンダムの先頭 3 武器の接続。
- 推定: pointer-table first offset からの slot 数（機体名 448、pilot 各 400、武器名 1408）。全 pointer は bounds-check 済み。実際の gameplay 使用対象数ではない。
- 未検証: 同名 variant の roster / scenario 対応、改名機構の有無や影響、全名前 codec、全画面の表示、retail boot からの UI 実行、SFC 側との一対一同定。SFC crosswalk は別成果で双方の根拠を合わせる。

## 再現

先行 `../scripts` の自作 `inspect_srw3_rules.py` と `mips_scan.py` を再利用する。

```sh
python scripts/test_name_decoder.py
python scripts/inspect_names.py /path/to/owned_exact_boot.exe ../scripts --output name-evidence.json
python scripts/verify_weapon_name_path.py /path/to/owned_exact_boot.exe ../scripts > weapon-path-evidence.json
# 必要な場合だけ、私有の小さな glyph preview を作る。repo に入れない。
python scripts/inspect_names.py /path/to/owned_exact_boot.exe ../scripts --output /private/names.json --private-preview /private/names.pgm
```

Decoder unit tests **10/10**、名前/描画系原命令 assertions **31/31**、dispatch checks **4/4**、武器系原命令 assertions **24/24** と 3 weapon samples が一致。これは静的検査と局所 bitmap 視認の組合せで、原 UI の動的実行 test ではない。既存 Ghidra/Redux を追加起動する必要はなかった。原 EXE・disc・save は変更していない。
