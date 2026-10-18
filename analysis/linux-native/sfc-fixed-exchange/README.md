# Selected private-ROM SFC core chain

実SFC原本の選択2actorを読み、新しい `sfc-growth-input` → `sfc-mech-input`
→ `sfc-prepared-input` → `sfc-core` を連結する、read-onlyのC++17検証器です。
**条件付きのoffline core比較で、game hookでも最終戦闘結果でもありません。**
原ゲーム、旧Python解析器、Redux、observerを実行せず、ゲーム状態・saveを変更しません。

今回の実ROM結果:

- ドラッツェ/DC兵士 L4 → GM/ハヤト L2: damage core **325**、hit core **99**
- GM/ハヤト L2 → ドラッツェ/DC兵士 L4: damage core **357**、hit core **86**
- O0 / O2+NDEBUG / ASan+UBSanの3構成で同一JSON、ROM前後SHA-256も一致
- 各構成 **7,451 synthetic checks PASS**、CLI拒否試験15件PASS

`private-rom-result.json` は新しいreaderで得た選択scalarと全14入力だけを記録します。
ROM、成長列、原source table、font、ゲーム生成C、実行バイナリは公開対象に含めません。
ファイル名のprivateは入力の分類です。結果JSONには原本のpayloadを含めません。

## 入力の同一性と検証器の分離

`fixed_exchange::verify(const std::vector<std::uint8_t>&)` は、サイズ1,572,864と
SHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`
を先に検査します。不一致ならsource recordをdecodeする前に例外で止まります。
SHA-256実装は外部依存を持たず、空文字・abc・56文字・100万文字の既知digestで検証。
このpinはSHA-256であり、SHA-1ではありません。

- `fixed_exchange.hpp/.cpp`: 選択2actor・candidate合意・既存4部品への接続
- `sha256.hpp`: source gate用の標準SHA-256、自作のhost算術
- `verify_private_rom.cpp`: read-onlyファイル入力、前後hash確認、JSON出力
- `test_fixed_exchange.cpp` / `test_cli.py`: 完全自作のsynthetic入力と拒否試験

ライブラリはファイルを開かず、`Result`を値として返します。325/99・357/86は
CLIの最終比較期待値にのみ存在し、ライブラリのactor入力やcore計算にはありません。
CLIはstdout/stderrだけに出力し、入力を開くmodeはread-onlyです。
失敗ではJSONを出力せず、非ゼロexit codeを返します。
`detail::derive_unpinned` とReaderはsyntheticテスト用の内部seamで、原本同一性を
保証しません。利用側は必ず `verify` を入口にしてください。

## 選択の根拠と、今回新しく読んだもの

PS1側は別作業の一度だけのLinux診断で確認したtupleを明示選択しています。
この検証器がその場のPS1 RAMを読むわけではありません。

- PS1 robot224 / pilot322 / weapon825、L4、気力100
  → SFC unit135 / pilot alias161・169 / weapon51
- PS1 robot211 / pilot170 / weapon784、L2、気力100
  → SFC unit115 / pilot20 / weapon178

alias161・169はROMのpointerをそれぞれ読み、同一能力recordであることを必須にします。
実読取では両方 `0x20E58`。campaign/加入variantの同一性までは主張しません。
武器は同定済みunitの実mounted listにちょうど1回あること、24件以内のterminator、
conditional bitなしを確認。PS1 weapon slotをSFC weapon IDとして流用しません。
名称・装備対応の同定自体は、出典の過去font/name調査を採用しています。

今回ROMから新しく読むもの:

1. 選択pilot/unit/weaponのpointer。record tableは各 `0x20000` / `0x20FC2` /
   `0x22F21`、bank04 high-half LoROM以外を拒否。
2. pilotのstep0 raw、+0x0B descriptor、その5能力別group/patternで選んだ成長列。
   group/shiftは操縦0/12、命中1/9、攻撃2/6、反応3/3、SP4/0。
   `0x22AB7+2*(group*8+pattern)` のpointerから必要なceil(L/2) bytesだけを借用。
   L個のhigh-nibble-first成長は既存growth部品が実施。直感は+0x0A、無成長。
3. unit+0x11 raw装甲 / +0x12限界を既存mech部品へ渡す。今回明示stageは0/0。
   これは保存済みpre-confirmation状態の記録に基づく条件で、callsiteの再観測ではありません。
4. weapon+5 base power tens / +6 unsigned accuracy。武器改造を入力に持ちません。
5. pilot+7 / unit+8 / weapon+10 のpacked rankの **SFC宇宙slot1**。
   jointの選択cell `0x1B98+pilot_rank+unit_rank`、武器係数の選択cell
   `0x1CC9+weapon_rank` をROMから読みます。PS1側rank4/係数120は使いません。
6. unit+4の `&0x30` から `0x1C5E+((bits&0x30)>>3)` のu16サイズ係数を読む。
7. 宇宙class候補24/36/37/38の `0x1E1B+2*class` のhit→damage係数対を読み、
   全候補が一致した時だけ採用。不一致・100超は拒否。今回は100/100が実読取で一致。

## 地形・状態の条件

宇宙slot1と候補membershipは、過去の原UIラベル/producer調査を文献として採用。
今回そのfont/label/RLE解析を実行し直したものではありません。候補係数のみ再読します。
元SFC scenario0 / tileset2で証明されたproducer domainに限定し、exact classはnull。
PS1 tile24とSFC class24を同じIDと認定していません。

別作業の `../linux-input-diagnostic/existing-state.json` はpre-confirmation state7で、
双方movement1/tile24/global byte41(low mode9)、variant0、parts0、機体stage全0です。
この状態と選択tupleが一戦の条件として継続している前提で準備しています。
全map、別mode、別actor、callsiteの全statusに対する適合を証明しません。
この検証器にはPS1 snapshot読み込みもlive gateもありません。

`explicitly_neutral` は **core用のstat補正に限定した条件宣言** です。
敵には既知のシールド防御L1があり、最終処理までneutralだとは宣言していません。
final damage/flags、当否・critical・盾RNG、RNG回数、特殊状態対応、HP/資源消費、
result所有、メニュー、save変換、ゲーム接続はすべて別gateです。
表示levelを製品初期levelに採用する方針もここでは決めません。

## 再実行

既存g++で新規C++部品だけをbuildします。外部packageの取得・実行はありません。

```sh
sh run_tests.sh
python3 test_cli.py > cli-rejection-tests.json
.build/verify-optimized /private/path/to/owned-original.sfc > private-rom-result.json
```

ASan+UBSanでも実ROMを読む場合:

```sh
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
  .build/verify-sanitized /private/path/to/owned-original.sfc
```

LSanのみexecutorのptrace制限に合わせ無効化。ASan/UBSanは有効です。
テストは全8pattern×L1..99×五能力のselector/growth、全14入力の連結、原入力不変、
pointer/範囲/alias/装備欠落・重複・conditional/terminator、候補不一致、invalid
size/係数、入力size/hash拒否を確認します。`assert`に頼らずNDEBUGでも有効です。
CLI検証の引数なし/過剰/存在しないfile/サイズ違い/正しいサイズのhash違いも
各3構成で非ゼロ終了・stdout空を確認します。テスト素材はROMから抽出していません。

ARM64検証は親作業で別実施します。このdirectoryのnative記録だけでは
ARM64・携帯実機でのPASSを主張しません。

## 出典

GitHubは読むだけで、旧プログラムをimport/実行していません。
取得したexact blob SHAは `source_provenance.json` に記録しています。

- [既存live boundary報告](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/REPORT_ja.md)
- [選択actor locator](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/live-stat-adapter/source_stats.py)
- [旧adapterのrecord/accuracy/size locator](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/live_adapter.py)
- [SFC成長・係数locator](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/sfc_rules.py)
- [限定宇宙意味契約](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/terrain-semantics/README.md)

Final ARM64/QEMU parent verification: 7,451 synthetic checks PASS; real-ROM JSON semantically identical to native (whitespace formatting differs). These are user-mode ABI checks, not handheld measurements.
