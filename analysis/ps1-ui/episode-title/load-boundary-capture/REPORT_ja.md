# 第1話ロード境界の最小実測

## 結論

既存native媒体からの1回のcold bootで、原loaderの二段読込を確認した。

- EFFECT.BIN index189：索引1sector → 本体5sector
- 3_MAP.BIN index0：索引1sector → 本体2sector
- 3_BANK.BIN index9：索引1sector → 本体15sector
- P_KOM.PAC：全体14sector

3つの索引付readはいずれも、呼出時の既存索引pointerがFFFFFFFFだった。原loaderの索引未保持経路を実際に通っている。秒数だけを変更する案より、**索引の再読を減らせるかを検証する根拠**が得られた。cacheは実装していない。

## 6.4秒の黒と測定範囲を分ける

新しいrunでは中間の画面を撮影していない。下記は、以前のA/V記録の黒期間に対応するVM境界と、新runのcall/return・VSyncを照合したもの。画素から黒の端点を再測定した結果ではない。

| 区分 | 新runのframe境界 | VSync差 | Redux guest cycles | 読込 |
|---|---:|---:|---:|---:|
| 最初の80からmap初期化returnまで | 9583–9940 | 357 | 201,644,882 | 14回、93sector |
| 表示準備tailから最後の91後まで | 9940–9960 | 20 | 11,045,614 | CD readなし |
| 黒外の共有音queue待ち | 9960–10122 | 162 | 91,433,926 | 2回、120sector |

主集計は上2段だけの377VSync、212,690,496 guest cycles。以前の完全黒6.37秒の先頭約0.06秒は今回の最初の80より前なので含まない。3段目を「黒ロード時間」に足していない。

終端は80010C77のVM fetch、タイトル背景遷移に入る前。同期残sector/handshakeは0/0、非同期pending/stateは0/2、未returnの計測callは0。戦闘・save操作・次話へ進めていない。

## 二段読込で何を測ったか

同期readは80100C10への呼出元を区別し、800589B0なら索引、80058B3Cなら本体として記録した。Setloc/SeekLのwrapper、read開始、各sectorの転送commit、handshake解除、同期waitのreturnを別々に計測している。

| 資産 | 索引先頭LBA | 本体先頭LBA | 索引のSetlocからhandshake解除 | うちSeekL wrapper |
|---|---:|---:|---:|---:|
| EFFECT189 | 212756 | 213948 | 18VSync、10,125,147 cycles | 14VSync、7,904,407 cycles |
| MAP0 | 156448 | 156448 | 25VSync、14,245,682 cycles | 21VSync、12,030,622 cycles |
| BANK9 | 156055 | 156192 | 15VSync、8,450,164 cycles | 11VSync、6,235,089 cycles |

3索引処理の区間差合計は58VSync、32,820,993 cycles。これをそのまま削減可能な時間と見なしてはいけない。3つともこの測定窓では初回readであり、通常のcacheを加えただけでcold missが消えるわけではない。

また、MAP0では索引と本体が同じ先頭sectorから始まる。本体を知るための索引readと、索引を解釈した後の本体readである。ロード命令を省略してよい証拠にはならない。

非同期区間ではEFFECT先頭LBA212756をさらに3回、各1sector読んでいる。同期APIとは別経路であり、今回の集計では「同じLBAの再読」と「同期索引read確定」を区別した。非同期索引consumerの追加静的照合は別の根拠として扱う。

## 展開とGPU待ち

主集計のdecoderは12回。入力113,021bytesから出力277,353bytesを生成し、call/return内の合計は6,602,727 guest cyclesだった。うち表示準備tailは2回、出力17,764bytes。

decoderの出力長は、入力/出力pointer差、戻り値v0、既存の結果length欄を照合した。資産の展開内容は公開していない。

既知GPU APIではLoadImageが383回、DrawSyncが163回。API内のguest cycles合計は各970,199と45,914。各callのVSync差は0だったが、GPUが全く働いていないという意味ではない。queueの後の処理、非同期DMA・割込み、すべてのGPU命令を網羅した計測ではない。

decoder・CD command/wait・sector転送driver・GPU upload/queue・GPU sync・残余を、実際の計測callの入れ子で分割した。内側の時間を外側へ二重加算しない。ただし残余やdecoder内部には未計測の割込み等が含まれ得る。非同期readの待機期間は、SDK wait関数が短くreturnしている間にも進むため、「関数外の残余＝純CPU処理」とは分類していない。

## 小さな索引保持案の条件

原loaderが索引readで要求するsector丸め前のprefixはEFFECT189が1,528bytes、MAP0が16bytes、BANK9が88bytesで、計1,632bytes。sector単位で3つ保持するなら6,144bytesになる。これらは候補のサイズ比較であり、安全なcache layoutの証明ではない。キーや失効管理等の追加領域も未確定。

観測した3つの同期readerは、索引・本体を801C0000へ読み、展開先に801D0000を使う。同じ作業領域は再利用されるので、索引をそこに置きっぱなしにはできない。専用領域の所有権、保存期間、overlay/場面切替での失効、割込みと再入の条件を確認する必要がある。

優先して評価する対象は、繰り返し使うEFFECTの索引。全資産cacheや別CPUへの移植へ拡大する根拠は、この1場面の計測だけでは得られない。実機速度の改善量もまだ予測しない。

## 時間と安全性

- cyclesはPCSX.getCPUCyclesのguest値。実PS1の実時間に換算していない。今回の全eventで減少0件。減少時はobserver/集計とも失敗させる
- VSync helperのbusy loopを毎回trapせず、GPU::Vsync時にPC・上位call stack・同期/非同期状態を記録した。helper単独の総時間は未測
- read開始から最初のsectorまで、SeekL wrapper内の時間は、機械的seekだけの時間ではない
- host側の主集計窓は6.788秒でobserver等を含む。全bootのcallback内で計測できた累計0.571秒は総overheadの完全値でも、黒期間だけの値でもない。setup/終了処理等を含まない
- PCSX ReduxのCDモデルの時間を実機へ外挿しない。観測modeは0x80。速度変更に伴う遅延が今回起きたとの主張はしない

原EXE・native EXE・既存loaded EXEの15区間byte一致と53命令gateを照合。原媒体、native媒体、原本card、実行用card複製は全てhash不変。新RAM書込・PC/GPR変更・snapshot restoreは0。テスト10件が通常Pythonと最適化Pythonで通過し、公開集計も両方でbyte一致した。Lua構文検査も通過した。

公開物は自作harness、段階/resourceごとの集計、説明、hashだけ。raw event、per-call/per-VSync詳細、資産・画面・audioはprivateに保持する。新しいrunは行わず、既存記録から再集計できる。
