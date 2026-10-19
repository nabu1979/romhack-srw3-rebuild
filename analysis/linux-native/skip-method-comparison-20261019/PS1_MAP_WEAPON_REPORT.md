# PS1のマップ兵器と通常戦闘：限定的な静的比較

2026-10-19、本人1792451259.181599の方式比較指示に基づく読取り調査。現行スキップ実装・build・ゲーム試験は停止したまま。新方式実装、元データ・saveの変更は行っていない。

## 結論

実際のMAP武器から89/08計算・89/09後処理へ至る経路を特定した。通常戦闘と計算核は共有するが、通常反撃を維持する単なる「描画なし入口」ではない。対象loop、消費、反撃結果、確定queueが異なるため、通常戦闘を丸ごとMAP経路へ渡す案Bは推奨しない。MAP_EFF一般演出という名前だけからの推定ではない。

## 原入力と確認方法

- UI統合版からのBOOT SLPS_025.30、SHA256 2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319。
- 既存原本、同入力の生成C、既存repoのname mapping/result/resource/counter-action資料を静的に照合。
- 原命令列・ゲーム資産全文・生成C・ROM・saveは本報告へ含めない。
- 武器種別と実行scriptの対応を追跡。全MAP形状・特殊武器・全イベントの網羅や動的実行を行ったという主張ではない。

## 1. 武器種別からの識別

既存の限定カタカナdecoderと原name tableで、武器32ハイメガキャノン、295サイフラッシュ、940サイコブラスターを照合。record[0]はそれぞれ9B/81/82で、上位2bitが2。同名の通常武器recordも存在するため、名前だけで統合しない。

- 800B85B4..800B85C8：record[0]上位2bitをeffective weapon+0x32のbits0..1へ複写。
- 85/03/01、handler800893F4の8008945C..80089494がこの種別値を取得。
- script80011C4Fで種別2→戻り5006→80011C5A。
- 続く85/03/03は下位6bit subtypeをtable801223C8で変換。上記subtype1/2/27は別indexから同じ80011CC7へ到達。
- 80011CC7の92/00/04後の相対jumpが80011E95へ。そこから80011F51、8001210Fを呼ぶ。
- 8001214E：89/08→80096FC4。8001217C：89/09→80097550。

注意：ここで80011E95はMAP scriptの開始opcode位置。通常戦闘の最後の08は80011E94であり、そのoperand値80011E95を使うv7の終了証明と同じopcodeを意味しない。

## 2. 計算核の共有と相違

通常89/04=8009426Cは800949F8から、MAP89/08=80096FC4は800974D0から、共通8009510Cを呼ぶ。

共通核は命中8007B17C、命中履歴/RNG scheduler8007C798、critical80098224、基礎damage8007B598を使用。結果record8013C110/8013C108、damage+2と表示用damage+4、descriptor構築80094C70も共用する。

同じ関数の使用だけでは同じ入力・呼出回数・乱数消費を保証しない。MAP89/08にも2側loopがあり、action条件によって両側の8009510Cを呼び得る。その後800974EC..80097518が副側record8013C108の撃墜bitをclearし、damage+2/+4を0へ戻す。通常反撃の結果をそのまま残す経路ではない。「MAPは反撃計算や乱数を一切呼ばない」とも言えない。

80093C88は武器種別2のとき80093CE4..80093CF8で現在選択対象8013C13Cを副側actor8013BFFDへ移す。対象を差し替えて処理する所有関係と、通常の固定2側を同一視できない。

## 3. 多対象と資源消費

8001210Fの86/00/07/00は8008A5BCのtable7枝8008A748へ入り、対象数[*8013BD78+0x4440]をloop上限へ設定、8008A770で80079FC4を呼ぶ。weapon slotへ0x80を付けないcallである。

通常89/05の80095A94は0x80付きで同helperを呼び、helper側のEN消費を抑え、descriptor由来ENを別に確定する。MAP開始時の基本EN/弾数消費と通常commit内の消費は同じ位置・契約ではない。

MAP scriptは86/01/00/01でindexを進め、85/07/00=80089684でindex/limitを比較して8001211Aへ戻る。対象loopは確認した。対象リスト生成の全形状、味方巻込み、全特殊条件は未確定。

## 4. HP・報酬・撃墜の後処理

通常89/05=800957A8は、HP減算8009598C→80095A64、撃墜時80095970→80095DACを使用する。現行Aはこの元commitと共通postludeを保持する。

MAP89/09=80097550は通常800957A8を呼ばない。

- 800979A8→800A5C20へ対象actor/effect ID/符号付きdamageを渡し、map側queueへ登録。
- 800A5C20..4Cはqueue countと8-byte entryを書くだけ。ここ自体はraw HP確定完了ではない。
- 80097904に対象raw EN減算。
- 条件付き8009771C→8007DCD8は資金側state、8009774C→8007DE70はpilot経験値側stateも更新し、返値を集計。
- 800976D0..80097700、800977D0..800977FC付近にpilot撃墜数field+6加算。
- 撃墜時追加list登録・actor状態bit更新も存在する。

queueから最終raw HPへのwriter、気力、撃墜イベント全終端、報酬表示/集計完了は今回の限定調査では未確定。89/09を呼ぶだけで通常の全結果が確定するとは結論できない。

## 5. 画面遷移・cleanup・復帰

識別したMAP主経路は通常80011E61→8001385Eの戦闘画面callを通らず、80011F51のsubtype別演出と対象loopを使う。戦闘画面の再構築を避ける実在例である。

ただしMAP側にも独自のqueue処理・後続call・終了scriptがある。音声停止/resume、effect task retire、queue drain、撃墜イベントを含む操作復帰の全境界は未証明。既存sfc-map-effect-child-contractのeffect-3 renderer-child報告は、武器種別としてのMAP攻撃全体を証明しない。

## 6. 保存済み証拠位置

repo読取り基準：00d77e626464235ee6e2c6b4a51613afb9ae22b5。

- analysis/sfc-ps1-rules/ps1/name-mapping/scripts/verify_weapon_name_path.py
- analysis/sfc-ps1-rules/ps1/result-boundary/REPORT.md
- analysis/sfc-ps1-rules/ps1/resource-handoff/REPORT.md
- analysis/sfc-ps1-rules/ps1/counter-action/REPORT.md
- analysis/linux-native/sfc-map-effect-child-contract/README.md

ローカルの同入力生成C（repoへは保存しない）：

- SLPS_025.30_full_133.c：4,1789,13362,16039行。種別分岐/loop/開始消費。
- full_136.c：28727,32948行。対象/反応選択/通常計算。
- full_137.c：3124,10222,26550,29892,34354行。共有核/通常commit/MAP89/08/MAP89/09/descriptor。
- full_142.c：15329行。map queue登録。
- full_148.c：9951行。武器builder。
- full_129.c：18567,19743行。資金/経験値helper。

行番号はこの保存入力からの生成版に対応する。再生成時は関数アドレスを主識別子として照合する。
