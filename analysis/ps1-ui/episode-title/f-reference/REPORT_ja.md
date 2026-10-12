# F 第1話: map上タイトルから開始会話・操作まで

## 結果

PS1 F（SLPS-01727）の代表第1話を通常起動し、**ブリーフィング → mapロード・既存9機の配置 → 同じmap上の話タイトル → map開始会話 → 最初の操作loop**を確認した。操作に対する移動範囲表示も確認した。本人の画面上の説明を内部処理の証明に代用していない。

第3次側の既存観測は「map背景 → 独立title → map復帰 → 生成16機・既存9機の配置」。今回のF例では既存9機の配置がtitle前にある。この相違を無視して、第3次のtitle表示だけを置き換えればFと全く同じ順になるとは考えない。

原disc・EXE・SCEDATA・元checkpointは不変。本人saveは使用せず、空の専用cardだけを使用した。ゲームのcode/RAM/registerへの書換え、EXE注入、新install、戦闘、セーブ、GitHub/repository変更はしていない。追加実行は終了している。

## 入力と観測範囲

- EXE: 1,269,760 B、SHA-256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`
- SCEDATA: 705,784 B、SHA-256 `eedef2c4db11c52c638f22f4e8292117175ec701b8feffb7a2f28acc24ae23aa`
- Raw disc: SHA-256 `4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25`
- 既設PCSX-Redux interpreter / software GPU / 2 MBと同じOpenBIOS。各runの原入力hashを前後比較し、終端code 0、timeoutなし。生成cardも全runで空cardのhashと同一。
- Startで開始menuを開き、既定のNew GameをCircleで決定。その後は通常のCircle入力のみ。方向入力・設定変更はない。入力のframeと押下/解除は全件記録。
- 自然系列run01–09: **10,800 frames、実行200.803秒**。
- 専用checkpoint再観測run10/11: **450＋954＝1,404 frames、実行27.338秒**。
- 合計: **12,204 frames、実行228.141秒**。11個のrunは1本の第1話経路と2回の部分再現であり、11場面のcoverageではない。frameを実機時間へ換算しない。

F固有VM dispatchは `8006834C`、opcode tableは `80127BC0`。VM argument pointerは `80145410`、current opcodeは `80145414`。第3次の番地やopcodeの意味をそのまま適用せず、F EXE内のconsumer/dispatchを確認した。

## 内部順序と画面の接続

frameはそれぞれのrun内の相対値。

1. **run07 f1442: mapロード**
   - 自然実行でselector1を確認。SCEDATA block `2544..5E67`、entry4 `322E`。
   - C4/00がstate+10へ27を書き、80/01のF handler `80085330`がmap archive index26をロードする。
   - この選択は「第3次のselector1だからFも1」と推定したものではない。
2. **run08 f44: titleより前の配置**
   - SCEDATA `3243` のCA/01に到達。既存rosterの4-byte recordを9件、終端FFまで確認。
   - f103のE9は継続pointerを保存して戻る。Fの保存先は `801476F8`。
   - f150のcaptureではmapと配置済みユニットが表示済み。
3. **run08 f266: title call**
   - 元script `80010A0F` の06 → `800108FC`。
   - `800108FE` の03 → `80010906`、`80010909` の04 → 一時script `801C0000`。
   - 専用title checkpointのreturn stackは `80010A14`, `801C02AA`, `801C0714`。title後の戻り先を直接確認。
4. **run08 f322–621: map上のtitle**
   - `801C177E`: 76/00。F handler `800E4174`から`8005E258`へ表示jobを登録。job data pointerは `801C1790`。
   - `801C178A`: 69/00。indexed signal0を待ち、成立後にclearする。
   - f601に `801C178C` の0A/0014へ進み、f621に `801C178F` の08で局所return。
   - f450のcaptureでtitleが同じmap/ユニット上に重なる。f600ではtitleが消え、mapが残る。
   - f266–621の観測eventではmap flags `8014A610 = 081B` が保持される。80/0Aがbit0を操作し、描画側 `80073574` がそのbitをtestして `80073868` を呼ぶことを静的確認した。GPU map renderer内の実行breakpointは今回は設けていない。
   - f150とf450の左50×232および下部280×72のmap領域はRGB555で全画素一致。title前後のmap同一性を、目視だけでなく選択領域のhashでも確認した。その他の領域にはtitleとユニットanimationによる差がある。
5. **run08 f631 / f791: 復帰と開始event**
   - f631に元script `80010A14`（次のargument pointer `80010A15`）へ復帰。
   - f791に `80010A1B` から共通scriptへ入り、scenario継続 `80191E18` を再開する。f1200は同じmapの開始会話。
6. **run09 f942–953: 最初のmap操作loop**
   - 開始eventからf942に `80010A20` へ戻り、f953に `80010A55` の84/00を含むmap操作loopへ入る。
   - 84/00のconsumerはcursor/scroll関連状態のsetupであり、hardware入力を読む命令そのもの、または唯一の入力許可flagとは呼ばない。
   - f970以降の通常Circle入力に対して移動範囲が表示された。unit移動確定・戦闘・セーブは行っていない。
   - run11は同じ前半を再現し、loop入口を検知した次のVsync、f954で終了した。run09とのVM event prefixは完全一致する。

タイトル表示の76/00 jobとmap側の描画状態が併存し、終了後に同じevent系列へ戻る点が変更目標の具体的な参照になる。一時領域 `801C0000` は既存用途であり、新しいUI用の空きRAMではない。

## 音声についての限界

このF title区間では、第3次で同定済みの81/1Fに相当するdispatchは観測されない。Fでは76/00の表示job、69/00のsignal待ち、0A/0014のdelay、returnという局所接続を確認した。

ただし、波形・発話・全sound経路を検査したわけではない。「Fの全経路に音声がない」とは主張しない。第3次の共用sound/CD idle待ちを一括削除する根拠にもならない。

## 実行sourceの版差と停止点

`SOURCE_VERSIONS.json` と各runの記録で一対一に固定した。

- v1: run01–07。自然boot/復帰、F VM/loader/継続の観測。
- v2: run08。map flagsとevent continuationの値を追加。
- v3: run09。早期停止点をopcode位置 `80010A20` で指定したため、argument pointerとの1-byte差で停止条件が作動しなかった。元の1,500-frame上限で正常終了し、移動範囲表示まで進んだ。このrunを「入口で止まったrun」とは扱わない。
- v4: run10。正しいloop側argument pointerへ修正済みだが、title-onlyの450-frame再現なのでその停止eventは発生していない。historical labelのinput_pollは意味を確定した命名ではない。
- 最終版: run11。名称をmap_command_loopへ修正。f953で検知、次のVsync f954で停止。breakpoint命令そのものの直前で凍結したわけではなく、同frame内の後続VM処理は記録に含む。

最終observerだけを過去run全部で使った扱いにはしていない。runnerは以前の安全境界付きrunnerとbyte一致し、SHA-256 `58632fcbd4f4951620dbc9140ead29f2e3c89e3fdd9595c8b0995913a416255b`。

## 検証・公開境界

`inspect_f_title.py --exe ORIGINAL_EXE --scenario ORIGINAL_SCEDATA --captures PRIVATE_CAPTURE_ROOT --output NEW_JSON`

- 入力hash、Fの静的consumer gate、9配置record、title checkpointのRAM/code・VM stack、source版SHA、全runの終端/順序、controller入力、snapshot lineage、空card不変を検証。
- title再現の画素はrun08 f450と一致。操作loop再現のVM prefixはrun09と一致。
- synthetic 12 testsは通常/`-O`とも合格。source差替え、主張されたsource SHAの不一致、空events、終端欠落、frame順序変更、同frame内milestone順序入替え、重複milestone、不正protobufを拒否する。通常/`-O`の実入力reportはbyte一致。
- 公開allowlistは自作source、hash、offset、最小control factとこの報告だけ。原ROM、ゲーム本文、graphic/音声payload、画素、RAM、card、snapshot、広範囲逆アセンブルを含めない。
- 全話・別分岐・skip・save/load・実機・改造後互換性は未試験。この結果はF準拠パッチの実装や合格判定ではない。
