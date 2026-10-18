# SFC neutral machine upgrade input (pure C++17)

SFCの未改造の装甲raw・限界と、明示した各改造段階から、隣接する
`sfc-prepared-input::UnitValues` を作る自作部品です。**ゲームへの接続はありません。**
武器改造の入力・計算・保存項目はありません。

## 入出力の契約

`build_upgraded_unit(const NeutralMechInput&, UnitValues&) noexcept`

- `Profile::observed_neutral_sfc_mech` を明示。unknownや未定義enum値は拒否。
- `PartsState::explicitly_absent` と `SpecialState::explicitly_neutral` を
  それぞれ明示。0初期化のunresolved、その他の値は拒否します。
  これは呼出側の宣言であり、SFC/PS1のflag配置やparts IDではありません。
  不明・装備あり・特殊補正ありをneutralへ読み替えてはいけません。
- `raw_unit.armor_raw` と `raw_unit.limit` は各0..255。
  入力はSFCの**未改造record base**。PS1表示/実効値、既に改造済み値、
  parts加算済み値を入れません。数値だけで出自を自動判別する機能はありません。
- `armor_stage` と `limit_stage` は各0..7。段階7も能力値計算として許可します。
  7→8の購入可否とは別で、8以上の段階は拒否します。
- 全整数はuint32_tで受け、狭い型への切り詰め前に検査します。
  より広い型やsigned値からの変換検査は呼出側の責任です。
- 装甲raw = min(255, base + 5×装甲段階)。限界 = min(255, base + 10×限界段階)。
  最大中間値は290/325であり、uint32_tのoverflowは起こりません。
- 装甲は出力でもrawのまま。戦闘基礎値への10倍は既存prepared builderだけで
  行います。従って装甲1段の影響は防御基礎値+50です。
- 全検査と計算を済ませ、最後にoutputを一括代入。すべての失敗で両fieldが
  不変です。通常の成功/失敗で入力は不変。outputをinput.raw_unitへ重ねた
  呼出しも、旧baseから両値を計算した後に指定されたoutputだけ更新します。

エラーはprofile、parts、special、raw値、stageの順で返します。
失敗時に前のoutputを新しい入力の成功結果として使わず、呼出側も処理を止めてください。
この部品はpartsのない通常状態だけを扱い、装備部品や特殊補正の合成順を推測しません。

## 根拠

既存 `analysis/sfc-ps1-rules/sfc/REPORT_ja.md` §1 と `sfc_rules.py::upgrade` に
上式・3bit段階・255飽和の記録があります。機体record+0x11が装甲raw、+0x12が
限界。改造routineはCPU 0x00AA2A..0x00AA7D、8bit加算/飽和helperは
0x00A642..0x00A668。文献のpacked値では限界bits6..8、装甲bits9..11です。

本APIは選択・decode済みの名前付き段階だけを受けます。packed値上位4bitは
別routineの移動用途が報告されているため「未使用」としません。
HP/EN段階を含めてpacked全体を解釈する機能はありません。PS1の保存値を
同じbit配置と決めつけたり、機体IDの数値一致から対応認定したりしません。

原本は文献上1,572,864 bytes、SHA-256:
`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`。
取得した文献のGit blob SHAとroutine範囲hashを `source_provenance.json` に記録。
過去の `bsnes_results.json` に改造算術35/35一致が保存されていますが、
**今回その旧プログラム・bsnes・ROMを実行し直したものではありません**。
本実装者は既存資料の読み取りのみ行い、原本の新規読取も行っていません。

## テスト

`sh run_tests.sh` で新規のmech/growth/prepared/core部品だけをコンパイル・実行。
O0、O2+NDEBUG、ASan+UBSanの三構成で、各 **12,632,268 checks PASS**。
`tests.log` と `validation.json` に今回の実測結果を保存しています。
LSanのみexecutorのptrace制限に合わせ無効化。ASan/UBSanは有効です。
親作業側でも同じ最終ソースをARM64向けO2でビルドし、QEMU user-modeで
12,632,268 checks PASSを確認しました。記録は `aarch64-test.log`。
これは携帯実機・実ゲーム上での検証ではありません。

- 256²のbaseと8²のstageの全積、**4,194,304入力**を検査。
  期待値は段階ごとのheadroom加算で作り、実装のstage乗算と最終capをコピーしません。
- 未定義profile/parts/special、256以上のbase、8以上のstage、UINT32_MAXを拒否。
  base255でも不正stageを省略せず検査。すべて失敗時の出力・入力不変を検査。
- 正常値で16,384通りのalias出力も検証。不正値もaliasで不変を確認。
- `-DNDEBUG`でも検査を省かないcheck関数を使用。

連結テストは既存growth部品の自作synthetic列とL3を用い、
pilot `{16,35,54,73,50}`、SP102を生成。攻撃側のbase `{4,20}` / stage `{1,2}`
をunit `{9,40}`、防御側のbase `{8,30}` / stage `{2,3}`をunit `{18,60}`に変換。
既存prepared builderへ渡し、全14入力を照合してcore damage305/hit65を確認。
さらに限界は攻撃rawをcapせず命中・操縦・反応へ適用され、装甲rawは一度だけ
10倍され、機体改造で武器powerが増えないことを検査します。
**これは自作算術例で、実ゲームの一戦・命中判定・最終damageではありません。**

## 接続前に必要なこと

呼出側は原本revision、SFC/PS1機体対応、未改造base、SFC段階、partsなし、
特殊状態なしを個別に確認する必要があります。まだそのlive adapterはありません。
`output` はpreparedのActorValues::unitへ直接渡せます。pilot成長、地形、気力、
weapon baseは各自の確定した別入力として用意してください。

HP/EN改造、資金・価格、購入メニュー、packed保存の変更、移動、RNG、資源消費、
ID照合、RAMアクセス、game hook、実ゲーム実行、武器改造はこの部品の範囲外。
原ゲームbytes、全table、ROM、生成ゲームC、実行バイナリは公開成果に含みません。
公開対象はこのdirectory直下の自作ソース・文書・記録のみ。`.build/`は除外します。
