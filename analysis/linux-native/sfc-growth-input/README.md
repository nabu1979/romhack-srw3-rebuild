# SFC neutral growth input (pure C++17)

明示した SFC の生能力・能力別の成長列・表示 level から、既存
`sfc-prepared-input::PilotValues` と互換の成長後能力を作る小さな部品です。
SP は別出力、直感は入力のまま保持します。**ゲームへの接続はありません。**

## 入出力の契約

`build_grown_pilot(const NeutralGrowthInput&, GrownPilotValues&) noexcept`

- `Profile::observed_neutral_sfc_growth` を明示。unknown や未定義 enum 値は拒否。
- `unsupported_special_flags == 0` のみ許可。この値はホスト側の拒否用宣言で、
  SFC/PS1 の flag 配置を表すものではありません。status が不明なら neutral と
  宣言して渡せません。補正・特殊能力の解決は呼出側の責任です。
- `displayed_level` は **1..99 の検証 domain**。ゲーム全体の最高 level を
  証明した値ではありません。0、100以上、flag付きの保存 byte を拒否します。
- `raw_pilot` の attack/piloting/accuracy/reaction/intuition と `raw_sp` は
  0..255。入力は **SFC の step0 base** です。PS1 effective 値や成長済み値を
  再入力すると意味が変わるため、この部品が自動変換することはありません。
- attack / piloting / accuracy / reaction / SP の五つの選択済み packed span
  を、名前付きで渡します。pilot ID、group、pattern の選択は行いません。
- 各 span は非 null で、少なくとも `(L+1)/2` byte が必要です。raw=255 でも
  span 検証を省略しません。借用先の寿命と実際の可読性は呼出側が保証します。
  C++ の pointer から dangling pointer を安全に判定する機能ではありません。
- `L` 個の nibble を **上位→下位** の順で加算し、`min(255, base + sum)`。
  最大中間値は `255 + 99*15 = 1740`。余分な byte と奇数 L の最後の下位
  nibble は参照しません。直感は無変換、SP は `output.sp` へ。
- 全入力検証後に計算し、最後に一括で output を代入。無効値・不足長・null
  等の失敗では output 全 field を変更しません。入力自体も書き換えません。

`output.pilot` を既存 `ActorValues::pilot` に渡せます。成長部品は機体の限界値を
適用しません。限界値による cap は従来どおり prepared builder が適切な field
に適用します。SP は14入力に混ぜません。

## level 基準の根拠

既存 `analysis/sfc-ps1-rules/sfc/level-display/REPORT_ja.md` と保存結果は、
通常の未フラグ経路について saved/roster/working/displayed level と成長 step
が同値で、±1変換がないことを示します。表示 level1 では最初の上位 nibble
増分を加えます。level0 は旧試験の人工境界であり、この部品には採用しません。

SFC の L 回と PS1 の L−1 回は、同じ表示 level における計算基準の差です。
表示番号の差ではありません。既存証拠は SFC 側を不具合と認定していません。
この部品は確認済み算術を実装し、初期 level や balance の選択はしません。

主な出典と取得済み Git blob SHA は `source_provenance.json` に記録しています。

- `analysis/sfc-ps1-rules/sfc/sfc_rules.py` の `pilot_growth`、`pilot_sample`
- `analysis/sfc-ps1-rules/sfc/level-display/REPORT_ja.md`
- 同 directory の `evidence.json` と過去保存済み `bsnes_results.json`
- `analysis/sfc-ps1-rules/sfc/evidence.json`
- `analysis/sfc-ps1-rules/integration/amuro-pure-fixture/fixture.py`

文献の入力原本は1,572,864 bytes、SHA-256:
`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`。
ここでは既存資料を読み、旧解析プログラムや原ゲームを実行していません。
この部品自身はファイルを開かず、入力原本を自動判別しません。

## テストと接続例

隣接する `../sfc-prepared-input` と `../sfc-core` の新規 pure C++部品にリンク:

```sh
bash run_tests.sh
```

O0 / O2+NDEBUG / ASan+UBSan の三構成で **各568,534 checks PASS**。
`tests.log` と `validation.json` に結果を保存。executor の ptrace 制限に合わせ
LeakSanitizer のみ無効化し、AddressSanitizer
と UndefinedBehaviorSanitizer は有効にしています。実行ファイルは `.build/` のみ。

`run_tests.sh` のテストは全て **自作 synthetic arithmetic/domain テスト** です。
全256 base×全256 byte×L1/L2、1..99の全level、6 fieldの範囲拒否、五つの
span個別検証、cap境界、入力と出力の不変性を検査します。さらに全五能力×
100 nibble位置×全99 level の疎な増分で、早い飽和が後半の添字ミスを隠す
ことを防ぎます。

`test_synthetic_prepared_pipeline` は独立に作った五列と L3 を使い、
raw PilotValues `{10,20,30,40,50}` / SP60 から、成長後
`{16,35,54,73,50}` / SP102 を確認します。その output.pilot を準備部品に渡し、
明示した unit/weapon/terrain 値から全14入力を照合し、core385/hit79 を確認。
これは実ゲームの一戦や命中判定を再現したものではありません。

保存資料には Amuro L8 の数値出力がありますが、読んだ資料から選択済み raw
成長列そのものは得ていません。結果値から列を逆算せず、公開の synthetic
テストにゲーム由来の成長列を埋め込んでいません。

追加で親作業側は同一 SHA-256 の原本を private に取得し、自作の
`verify_private_rom.cpp` から既存文献の pointer/selector を読み、新部品に渡して
pilot3 の L1/L2/L8 を照合しました。native O2 と AArch64 O2 + QEMU user-mode の
両方で3/3一致。実際の列はファイル入力で読み、コードやログには埋め込みません。
`private-rom-test.log`、`aarch64-private-rom-test.log`、
`private-rom-validation.json` に親実測の結果と入力 hash があります。
reader はサイズと既知 pointer/descriptor を検査しますが、SHA-256 自体は計算
しません。実行前の原本 SHA-256 照合は呼出側の必須前提です。ゲーム実行・
live association・game hook を行った検証ではありません。

## private golden 入力の文献 locator

下記は既存資料の位置・selector 情報です。この実装は抽出を行いません。
原本の同一性を確認した呼出側のみが private 入力の作成に使えます。

- pilot3 pointer: file `0x20006` の u16LE → bank04:`0x8182`、record file `0x20182`
- descriptor: record+`0x0B` の u16LE、保存資料では `0x3289`
- base: 操縦+`0x0D`、命中+`0x0E`、攻撃+`0x0F`、反応+`0x10`、SP+`0x11`
- 直感: record+`0x0A`、成長対象外
- pointer table: file `0x22AB7 + 2*(group*8 + pattern)`、u16LE
- groupとdescriptorの3bit shift: 操縦0/12、命中1/9、攻撃2/6、反応3/3、SP4/0
- pilot3 の五つの pointer word: 操縦`0x22ABD`、命中`0x22AC9`、
  攻撃`0x22ADB`、反応`0x22AE9`、SP`0x22AF9`
- bank04 pointer p の file位置: `0x20000 + (p & 0x7FFF)`。L8なら4 bytes、
  L99なら50 bytesを、原本とtable境界を確認した上でprivateに渡します。
- 保存済み L8 比較値は API 順 `{34,47,77,73,200}`、SP86。
  これは診断用 mirror fixture の数値で、移植後の初期 level 選択ではありません。

## 範囲外

ID・成長pattern・地形・初期level・特殊flagの自動推測、RAMアクセス、game hook、
UI接続、SFC/PS1 builderの追加呼出し、RNG、HP/SP消費、保存変更はありません。
武器改造stage引数もありません。元ゲームbytes、成長table、ROM、生成ゲームC、
実行バイナリを公開成果に含めません。エラーを neutral と読み替えて進めないでください。

## 原本照合の再実行

verify_rom_input.py は既知SHA-256を検査してから、引数で指定したローカル検証実行ファイルを呼びます。verify_private_rom.cpp単独ではサイズとpointerのみ確認するため、必ずこのhash確認を先行させます。最終568,534件のsynthetic試験もARM64/QEMUで再実行しPASS。これは携帯実機評価ではありません。
