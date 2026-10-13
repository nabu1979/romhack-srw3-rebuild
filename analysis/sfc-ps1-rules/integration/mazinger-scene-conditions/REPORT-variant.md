# 第1話初期マジンガーZの限定対応

2026-10-13。SFC第1話の初期配置は **robot36 / pilot45 / 冷凍ビームslot4**。既存PS1第1話自然観測の **unit4 / raw2 / pilot row2 / 人物ID85 / robot30 / slot0** とは、この場面の「甲児が搭乗するマジンガーZ」として対応を結べる。全話を通じたvariant対応の確定ではない。

## 選択根拠

- 既得のscenario index0配置pointer `$0301C0` → `$030260` と、初期roster / 配置consumerを使用した。cold resetから第1話への到達は既存の強い静的根拠に依拠し、今回は再起動・実行していない。
- roster `$0302FC` はpilot45、内部level6、robot36。通常配置 `$030323` は座標(4,21)、pilot45。配置recordは機体IDを持たず、pilot → roster搭乗機体の順に結ぶ。
- roster consumer `$00AC1D–00AC44` は4byte行からpilot登録と機体登録へ渡す。配置consumer `$00AD03/$00AD0B` はpilot ID検索と搭乗unit検索を順に呼ぶ。既存の両検索consumerを含む7spanをhash再照合した。広い制御フローの新規解析はしていない。
- 初期roster11件中robot36は1件、robot37は0件。この11件すべてをmap上の配置数と扱っていない。
- SFC pilot45のfull名pointerは `$035393` → `$035606`、short名は `$035AA8` → `$035C84`。原fontの選択3字をprivate描画して「兜甲児」/「甲児」と目視確認した。公開物は読み、offset、length、hashだけで、画像や原文字列bytesは含まない。
- 既存固定表ではrobot36/37は同名、冷凍ビームはどちらも武器34・基本EN5。ただし36はslot4、37はslot3。第1話roster接続で36を選んだのであり、同じEN値やslot番号で選んだのではない。

## PS1保存観測への接続

既存 `positive-en-handoff/README.md` とrun45保存最終画面の「マジンガーZ・甲児・冷凍ビーム」に依拠する。選択UIはEN175/180、気力100。run46が正常1往復として成立した既存記録を使い、新たな自然操作は行っていない。

run45 final RAM とrun46 initial RAMは同一SHA-256 `317c1dbff384814dd0ffdd2cb131ee05288f0a86afd713b4527d2126230f6979`。run45 snapshotは `930eb586a563bd20b5cc51d7d3a3467ad56d778b9c51dd8773745d68eade6994` で、保存controller planとrun46入力receiptに一致する。run46のrun/events/initial/final JSONおよびfinal RAMも公開済みclean集約のhashへ照合した。

既知field経路をこの保存RAMからread-onlyで再抽出した。

1. unit4の+2 byte → raw row2
2. raw row2の+0 u16 → robot30、+16 byte → pilot row2
3. pilot root `$8013BD38` の示す配列の12byte行2 → `$8019A6D0`。その+0 u16 → **人物ID85**

pilot row2は人物ID2を意味しない。SFC pilot45とPS1人物85の数値は別であり、SFCのroster接続と両版の名称・場面根拠で対応させる。PS1のfull-name字形や同名alias全体は今回解読していない。短名だけの全人物一意検索とも扱わない。

## 成果の境界

閉じるのは「第1話の初期マジンガーはSFC36か37か」と、この既存PS1自然観測への限定identity対応だけ。

- robot37の役割・形態名・登場/切替条件は未確認。別形態と断定しない。
- PS1 robot30 → SFC robot36を全話・全saveに使う一般mappingは未確定。
- SFC(4,21)とPS1の座標・map topologyの一致は主張しない。PS1のmap・配置を変更しない。
- PS1 run46と同じ進行時点のSFC自然状態は観測していない。SFCの初期宣言rosterを結んだもので、後続event・変形・装備変更等を経た全状態の一致や一意対応ではない。
- SFCでの自然武器選択、全使用資格、現在EN、実戦消費、採用仕様、native接続はこの資料からは確定しない。
- 既存 `mazinger-base-en/mapping-evidence.json` の全般的な未確定欄は変更せず、別scopeの証拠として追加する。

## 再現・検証

原本SHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`、1,572,864 bytes。原本と既存captureは前後hash不変。新しいゲーム/CPU実行、PS1原本読取り、書戻し、停止中のTIM/parser/helper配置/native-skip接続は0。

`variant.py` はsource10件のhashを固定し、SFC既得配置の限定再抽出、3字の名前解決、選択装備scalar照合、PS1既存RAMの人物ID field抽出を行う。新規JSON以外を書かず、CLIは入力を読む前に出力alias/既存path/外部directoryを拒否する。原bytes、font、画面、RAM、save、原命令listingは出力しない。

32 host testsが通常/-O双方で成功。exact原本を使った再抽出2回一致、原本1byte違い拒否、36/37・slot・版間ID混同、pilot row/人物ID混同、roster/配置重複、未知glyph、consumer span改変、snapshot chain改変、出力overwrite/symlink/hardlink/外部path拒否を含む。元CPU命令の独立実行32件ではない。

```sh
export SFC_REPO=/path/to/repo
export SFC_ROM=/path/to/owned-exact-original.sfc
export PS1_OBSERVATION_ROOT=/path/to/private-existing-captures
python -B -m unittest -v test_variant
python -O -B -m unittest -v test_variant
python -B variant.py --repo "$SFC_REPO" --rom "$SFC_ROM" \
  --observation-root "$PS1_OBSERVATION_ROOT" --output variant-recheck.json
```

元repoのfirst-scenario資料がsparse checkoutにない場合だけ、GitHubの同一固定revisionから復元した `evidence.json` / `inspect_first_scenario.py` を `--restored-first-scenario` で指定できる（testsでは `FIRST_SCENARIO_RESTORED`）。元repoパスにあるfileをoverlayで隠すことはできず、いずれもsource hash一致が必須。original/capture環境変数がない場合はexact-source testsをskipしたと明示する。

公開allowlistは `variant.py`、`test_variant.py`、`variant-evidence.json`、`variant-source-pins.json`、`variant-validation.json`、本reportの6件。private glyph画像、復元作業用copy、test logはこの追加公開に含めない。
