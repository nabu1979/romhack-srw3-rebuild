# 第1話のvariant・使用資格・既知防御EN条件

2026-10-13。既存の第1話配置資料とPS1自然戦闘の保存観測を再読し、前段の[基本EN-only接続](../mazinger-base-en/README.md)に残った条件を狭めた。追加ゲーム起動・CPU実行・原本変更・native接続は行っていない。

## 今回閉じたこと

**SFC第1話の初期マジンガーZはrobot36、pilot45「兜甲児」、冷凍ビームはslot4／weapon34。** roster宣言からpilot経由の配置consumerへ接続し、同名robot37を除外した。PS1の保存開始RAMではunit4→raw2→pilot row2→人物ID85を確認し、保存UIの甲児／マジンガーZと結んだ。row番号と人物IDは別である。

これは第1話初期の対応。PS1 run46と同じ進行時点のSFC自然状態、robot37の役割・切替条件、全話・全save用の対応は未確認。以前の一般的なvariant未確定資料は履歴として保持し、ここで限定scopeを追加する。[配置・人物の根拠](REPORT-variant.md)

**この1組の両方向で、既知の防御EN20 producerの必須武器bitは0。** 冷凍ビーム34のrecord+0は0、反撃側の対応武器51は64で、どちらもbit0x20が立っていない。敵は保存PS1 robot224／slot1→weapon825と、既存のSFC robot135／slot0→weapon51を結んだ。freshな既知処理で当該flagを新規生成する条件は満たさない。

この結果を全追加効果なし、残存flagも自動消去、SFC自然総消費5の証明へ広げない。追加EN20は被攻撃側の条件付き効果で、撃つ側の基本ENへ自動加算する費用ではない。[資格・追加効果の根拠](CONDITIONS_REPORT.md)

## 使用資格で残る一点と実入力

- PS1では移動後・隣接する対象へ冷凍ビームを通常選択し、攻撃／反撃まで成立した。現在EN175、気力100は保存観測値。
- SFC固定表では実装備group8で弾数gateを迂回、基本EN5、record+9=0でその閾値gateを迂回する。PS1の現在値175を渡す純計算ならEN gateを満たすが、SFC自然現在ENを観測したわけではない。
- 既知selection span末尾を限定確認。record+4がcacheのlow byteへ入り、選択3mountの値1はlocal gateからcallee `$0098C7` へ進む条件になる。ただしslotが実際の選択cacheに載り、資源sliceを通過する前提がある。
- `$0098C7` のcarry結果がslotの拒否bitを決める。このcalleeの意味・必要入力は未解明。前段のruntime list membershipも未証明。raw値1だけから射程全仕様・移動後可否・対象/地形適合を確定しない。

したがって基本EN host adapterのUNKNOWN拒否は緩和しない。元PS1の自然受理をSFCの全資格確認として流用しない。HP・命中・反撃・追加費用・native writerの統合も今回行っていない。

## 次の有限な確認

製品接続に先立つ最小候補は、上記callee1件のconsumerと入力を同定し、保存場面から意味を保って渡せるか確認すること。今回そのcalleeを追跡していない。

自然確認が必要なら、原SFCの初期variant36で冷凍ビームを通常操作で一度選び、対象確定の最初の受理または拒否で停止する。unit／装備ID、現在EN、閾値対象値、移動状態、双方の座標・環境、選択cacheと判定結果を記録する計画とする。人工RAM設定や全map探索は不要。この一度の受理だけでは総消費・呼出し順・全使用資格まで証明しないため、目的をその局所条件へ限定する。今回は計画のみで実行していない。

原挙動の回帰と製品の採用判断を分ける。未知の挙動を不具合と断定したり、原実装の不具合をそのまま採用したりしていない。停止中TIM/parser/helper配置/native-skipへは依存しない。

## 保存・再検証

variant32件＋conditions13件の計45 host testsを通常／`-O`で実行し、原本・既存captureの再抽出を含め全件成功。旧基本EN接続の54 testsも両modeで成功した。これらはゲームCPUの45実行ではない。

各reportにexact-source用の環境変数とCLIを記載した。このdirectoryで `python -B -m unittest -v test_variant test_conditions` と `python -O -B -m unittest -v test_variant test_conditions` を使う。原本等を指定しない場合は31 host testsが成功し、conditionsの3件とvariantのexact-source class内11件は未実行になる（unittest表示はRan34、skip4）。原本検証を行ったと誤認しない。

source pin20件は既存commitのGit blob／SHA-256と照合した。公開物は自作抽出code、選択された数値・名前・offset・hash・説明のみ。原本、RAM、画像、save、全listing、private URLは含めない。最終集約は`validation.json`、個別結果は`variant-validation.json`／`conditions-validation.json`。
