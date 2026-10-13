# SFC正EN 1武器の限定連鎖: ハンドビーム

2026-10-13。武器323「ハンドビーム」の**基本EN5**を、SFC原本の固定表と既知の小さい命令範囲で確認した。原本はread-only。ゲーム起動、CPU実行、インストール、本体・save変更はしていない。

これは原挙動の有限な回帰資料であり、製品へ採用する仕様・修正案・完成したresource adapterではない。SFCの戦闘/成長設計に使う事実と、残る不明点を分ける。

## 同定した1件

- 武器ID323、record file `0x24115`、pointer slot `0x231a7`
- 名称entryはSFC category `0x14` / index67、string file `0x37180`。本文字列とhashのみ保存
- robot record ID28のslot0、robot record file `0x21448`、mount file `0x2145e`
- 実mountの武器IDは323、ammo group8、bit15条件tailなし。機体名・自然状態のunitは未同定
- record+7の基本弾数0、record+8の基本EN5、record+9の別閾値0

名称は既存 `integration/combat-boundary/live-adapter/live_adapter.py` の確認済みREADINGSを利用する。`REPORT_ja.md` §4は両版の原fontで選択字形を辿った根拠を述べ、保存evidenceにSFC pilot20「ハヤト コバヤシ」とrobot135「ドラッツェ」があり、「ハ」「ド」もSFC側で確認済み。今回の名称はそのsubsetで直接読み取れる。名前をPS1の武器から推測せず、字体の追加解釈もしていない。これらの資料をsource pinに含めた。

基本弾数0から弾数迂回を推定していない。実mountのgroup8を使う。抽出器はこの1名称entry・1武器record・1robotの先頭mountのみを読取り、全武器表や機体名一覧を出力しない。

## 使用判定から消費まで

1. 選択準備 `$00979A` 系はIDを`&0x03ff`して武器pointerを引き、record+8/+9を `$7F7C80+slot*2` へ写す。group8は現在弾数の検査を迂回する。
2. `$009836–$009849` は+8の5を取り出し、現在EN byte `$1786+unit_index` と比較する。不足なら拒否する。+9は0のため、このrecordの追加閾値検査は迂回する。これで成立するのは**局所resource/threshold gateだけ**。射程・対象・移動状態等を含む使用全資格ではない。
3. `$009C7E–$009C83` はrecord+8/+9を `$0EDC` へ読む。通常準備 `$02D120` のM16 STZは `$0E98/$0E99` をともに0にする。`$02D154/$02D1A0` は `$0EDC&0xff` をM16 TSBで `$0E98/$0E99` にORする。加算ではない。各操作の高byteは0なので、重なる隣byteは保存する。counter経路へ到達する条件・ゲーム全体の準備順は別である。
4. commitの `$02D1F1–$02D1FC` / `$02D246–$02D251` はM8のSEC/SBCを使い、不足時は0へ丸めて現在EN byteだけに書く。隣byteは変えない。counter ENは後段のcounter弾数helperの条件より前なので、両者を同じ条件にまとめない。

仮定を「cost pair初期化済み・追加寄与なし・この武器・commit1回」に限定すると、人工入力EN4は局所判定失敗で消費traceを出さず、EN5→0、EN6→1、EN255→250になる。実ゲーム観測値ではない。孤立した減算関数へEN4/cost5を渡す負対照は0になるが、自然戦闘でこの不足入力が到達可能とは主張しない。

## bit20追加と未解決の順序

既知 `$02D53C–$02D57E` は8-bitの+20と255飽和を行う。`$0E85` bit20をcounter costへ先に適用し、`$0E85&0x8f` が非0ならreturn、残る場合だけ `$0E87` bit20をprimary costへ適用する。この局所順は既知だが、flagのゲーム上の意味とTSBに対する全caller順は未同定。

人工順序対照は `20 OR 5 = 21` と `5 + 20 = 25` で異なる。どちらもこの武器の実戦総消費とは認定せず、total_battle_costはnullのままにした。TSBを2回適用しても5だが、減算を2回適用すれば再度減る。一回保証はcaller側の未解決事項である。

このSFC武器をPS1の冷凍ビームに対応づけていない。この抽出器はPS1原本入力を読まず、版をまたぐ武器・機体・IDの対応や同一仕様を主張しない。

## 既存PS1観測との対応と差

[冷凍ビームの保存自然観測](../../ps1/positive-en-handoff/README.md)と[clean集約](../../ps1/positive-en-handoff/clean-mazinger.json)では、PS1 weapon120を通常選択して戦闘が成立し、味方raw2のEN175→170をprimary writer1回で観測した。追加writerは170→170、追加EN0だった。今回SFC weapon323の基本ENも5だが、別名・別ID・別機体の独立例であり、同じ武器の版差比較にはしない。

- 証拠の段階: SFCは固定表＋既知codeの静的連鎖と条件付き人工fixture。PS1はその1入力の自然使用・commitまで観測済み
- field幅と準備: SFCはrecord+8のbyteを0EDC経由でcost byteへOR。PS1はrecord+0x0dのu16をeffective武器+0x0aへ構築し、descriptor+0x16へ加算して+0x18にも複製
- 減算: SFCは現在EN byteの不足を0へ飽和。PS1の既知store sliceは現在ENをu16で保存し、不足入力ならwrapする。後者の幅/丸めは[保存EN経路](../ps1-en-chain/README.md)と[evidence](../ps1-en-chain/evidence.json)による静的結果であり、不足資源で自然戦闘が成立する証拠でも不具合認定でもない
- 共通の境界: 全追加cost、全特殊経路、一般的な一回保証は未完成。原版回帰結果を製品仕様へ採用する決定はしていない

比較は上記の既存自作資料だけを再読した。今回PS1原本の追加読取り・解析・実行はない。比較資料4件もsource pinに固定した。

## 不具合・採用の判定

基本EN5、不足拒否、byte飽和、TSBのORは原実装の確認事実。ORと+20の順序差は、自然到達と意図が未確認のため不具合と認定しない。不足入力の孤立関数結果も自然発生する不具合の証拠ではない。今回は確定不具合や修正仕様を新たに採用せず、追加costの意味・呼出し順を技術的未確認として残す。

## 検証・再現

- `positive_en.py`: hash必須の小抽出器とhost-only純計算
- `source-pins.json`: 現存する自作source12件のhash（SFC連鎖8件＋比較資料4件）。既存resource-chainの5件pinも再検査
- `evidence.json`: 選択scalar、5個の既知code range hash、疎な命令gate数、人工境界例、不明点
- `test_positive_en.py`: 21テスト。通常/`-O`で成功。現在EN全256値、cost5の全65536 EN/隣byte組合せ、TSBの重なりと反復、飽和、invalid入力、原本hash拒否、出力の上書き/symlink/外部path拒否を含む
- `validation.json`: 今回の実行結果と自作成果物hash

```sh
cd /path/to/repo/analysis/sfc-ps1-rules/integration/sfc-positive-en
export SFC_REPO=/path/to/repo
export SFC_ROM=/path/to/owned-exact-original.sfc
python -B -m unittest -v test_positive_en.py
python -O -B -m unittest -v test_positive_en.py
python -B positive_en.py --repo "$SFC_REPO" \
  --rom "$SFC_ROM" --output evidence-recheck.json
```

テストはSFC_REPO/SFC_ROMで入力を指定する。SFC_ROMなしでは原本抽出照合1件をskipし、hostテストと保存source pin検証だけを行う。今回の21件成功には原本抽出照合も含む。CLIの`--output`はこのmodule directory内の新規ファイルのみ許す。原SFC SHA-256は `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`、1,572,864 bytes。抽出前後で一致を確認する。保存時に直接12件＋継承5件のsource pin（重複除外15ファイル）を、基準commit `f6d1b1a27b0a051612c309c4f71013e8637c1f29` のGit treeとSHA-256/Git blob SHAで照合した。

65816 native mode、明示M/X幅、binary arithmetic `D=0`、callerが設定したdirect-page/data-bank contextを前提とする。線形decoderとhost testsはCPU実行oracleではない。原bytes、全disassembly、RAM dump、原save、font画像は保存成果物に含めない。

## 完了境界

**この1件の基本EN局所連鎖は静的証拠と人工境界fixtureで閉じた。** ここを確かめるための自然起動は不要。実戦で本当に使えること、実際の総消費、追加costの発生/順序、命中/外れ/取消し/撃墜・特殊経路、exactly-onceを確定する段階では、限定された自然観測か追加caller証拠が必要になる。今回それを始めていない。

成長・damage全体やnative接続へ広げず、停止中のTIM/parser/helper配置/native-skip解析も再開していない。原挙動の不都合をそのまま採用する決定も、根拠のない修正も行っていない。
