# F風会話枠・固定pool再配置のnative限定試作

## 判定

**固定1案は、private disc copyの自然cold bootから対象上下会話を経て、両枠close＋120 VSyncまで成立した。** PC/GPR/RAM注入、外部EXE起動、snapshot復元は0。emulator開始は1回だけ。枠のみの候補であり、Fの顔画像への交換、opening native変更との統合、全画面対応、恒久採用の成功とはしない。

元resource0とpalette bank7は起動時から置換され、旧resource0のfallbackは保持していない。今回の成立はこの1場面の有限観測に限る。

## ファイルと住所の安全性

- hash固定のrecipe・全入力・各旧word・元所有範囲を強制。原本EXE/BIN/CUE、参照EXE、元cardは不変。出力は専用private内のfreshコピーのみ。
- poolは8003703C..800506EFの104,115 bytes内だけ。最後の67 bytes、次のpadding/独立構造、atlas/map-table anchorは保持。
- font slot80038144、data80038148へ移動。90,112-byte rawfontそのものは完全一致。4命令のLUI/LW signed carryを検証し、lowだけ更新する負対照を拒否。
- 全71 table解決を検証。resource0だけF mapへ置換し、他70 logical mapsは独立decoderで元decodedと完全一致。既存63/69 aliasと、新16/17 aliasを検証。
- EXE長1,230,848 bytesとheaderは不変。EXE実差分69,682 bytesは圧縮pool・rawfontの住所移動等を含む。69,682 bytesの絵やfont内容を変更した、という意味ではない。
- 元と同じEXE extentへ埋め込み。変更49 raw Mode2/Form1 sectorsだけのpayload/EDC/P/Qを更新。全246,255 sectorsを原版と比較し、sector header/subheader、その他file、file末尾、pregap/audio32,104,800 bytesは不変。変更sectorの元/候補EDC/P/Qは独立encoderでも照合。
- 最終builderのread-only再構築で、実行済みEXEとのbyte一致を通常/-Oで確認。discを再生成する追加実験は行っていない。

## 自然起動と表示の比較

同じ自然入力の既存baseline-02とRAM candidate-02を再利用。START f3900..3930、f4500..4530、CIRCLE f5400..5430、START f8430..8445、f8700以降150framesごとのCIRCLE15frames。両枠closeで入力を止めた。

- f1030の自然ロードwholeEXEがnative候補payloadと完全一致。f1664/f5660の自然atlas展開、f1672/f5668の自然GPU upload（448 tiles）が候補と一致。
- font pointer80038148とrawfont全90,112 bytesをcapture時に確認。自然map decode16回もprivate期待値と一致。
- 原版と同じf10202で上下両枠close、f10322で終了。顔setup10回、枠map16回、観測した非対象map競合0。
- 119組（定期採取117capture＋initial/final）すべてで、native全画素が既存RAM候補と完全一致。
- 原版との顔291,200画素差0、active枠外差0、bank7以外のpalette全byte差0、顔primitive/寸法/位置差0。
- F原EXEを独立decoderで再展開した外周期待値を、active上93枚・下89枚、計182枠すべてでhard fail検査。1枠5,882 opaque画素、計1,070,524画素一致、mismatch0。各枠6透明画素は背景依存のため除外。
- font-bank3非zero色に該当する会話文字領域の画素を、原版→native/native→原版の双方で検査。182,005画素差0。これは色による限定的な文字画素分類であり、独立した全glyph maskの再構築ではない。
- U+28からの8,192-byte capture bufferも全119組一致したが、62組は全zero、57組はnonzero。この一致だけを文字表示の証明には用いない。上記の実画素、rawfont、font pointer、非枠primitive、RAM候補全画素一致も併せて判定。
- 34,760 primitiveはRAM候補と完全一致。原版と24,520件完全一致、残り10,240件は枠UV/CLUTだけ。座標・寸法・色・順序・caller・packet addressの追加差0。

## eventの正規化と残るPC差

font pointerと圧縮map record住所の意図した移動を、名前付きfieldだけで旧住所へ正規化。VM引数など任意の数値は正規化しない。対象control/resource/transfer集合10,091件について、入力frame/buttons、VM、BGM、同期breakpoint、state等は一致した。

ただしVSyncの非同期入力callbackで採ったPCには8件の差がある。旧→新はf3900:800FD058→800FD010、f8715:800FCE70→800FCFD4、f8850/f9015/f9465:800FD010→800FD058、f9150/f9450/f9765:800FD058→800FD010。

さらに全共通event集合11,806件まで確認すると、非同期sample PC差は計685件（controller8、state_change673、progress3、map_change1）。これらPCを別記し、その他fieldは一致した。**命令lockstep・全生event完全一致とは主張しない。** 共通集合ではobserver初期メタ、native専用map検証16件/menu採取3件、atlas観測メタの差を明示的に扱う。ゲームstate差を任意に削除していない。

## 初回atlasとmenuの限界

RAM試作と異なり、今回の初回boot atlasもF bank7/tilesへ変わる。元atlasの初回uploadと異なることを確認し、変更を隠していない。

同じ起動中のf4800/f5355/f5390でmenuを採取し、logoとmenu文字の整った表示を目視確認した。font pointerは新住所。対応する原版menu画像はbaseline-02にないため、**menuは候補側観測のみ**。既知AddPrim経路はこのmenu区間でpacket0件だったので、bank7 sprite観測0をmenu安全性の証拠にはしない。追加runは行っていない。

## 検査と公開境界

- synthetic18 testsは通常/-Oで合格。
- 実データ9負対照（入力hash、pool hash、旧table word、signed carry省略、owner外1byte、最後の下枠外周1画素、顔1画素、枠外1画素、文字色1画素）はすべて拒否。検査は一部の良好captureだけでpassしない。
- 最終解析とEXE再構築は通常/-Oで各々同一JSON。observer/runnerは実行時hashと同じ。
- publicは自作source/tests、数値/hash evidence、report、manifest/checksumのみ。ROM、patch bytes、asset/map/font、palette列、画面、RAM、card、event列、primitive列はprivate。
- Sourceは既存hash固定のrepack/codec/独立decoder/raw-sector helperを参照する。公開物だけにゲームbytesは含まれず、再計算には本人管理のprivate入力が必要。
- 未検証: 元実機、全話・他場面、未知consumer、resource17 pointer identityへの依存、条件付きfallback、全GPU/DMA writer、opening/title/battle変更との統合。今回は固定1案をここで閉じる。

再計算はanalyze_native.py --output NEW_JSON、verify_existing.py --output NEW_JSON、python -B -m unittest discover -s . -p test_native.py。run_native.pyは新たなprivate試行を開始するため、単なる再解析には実行しない。
