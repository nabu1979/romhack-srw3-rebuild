# 第1話マップ上タイトル・ネイティブ統合試作

## 結果

既存のopening＋F風枠統合版へ、タイトル変更8バイトとFの元処理で確認したdelay値180を加えた1案を作成し、自然cold bootを1回だけ実行した。独立タイトル背景を出さず、マップ上に全文タイトルが現れ、その後の配置・開始イベント・map loop setupまで正常に進んだ。

- RAM注入、CPU PC/GPR編集、外部EXE起動、snapshot復帰なし。
- 実行時間約223秒、12284VSyncで予定どおり停止。guardエラー・timeoutなし。
- 元ディスク、元EXE、既存統合版、旧8バイトRAM成果は不変。
- 14試験が通常Python・最適化Pythonの両方でPASS。

## 確認用ファイル（private）

- `native-01/title-preview.mp4`: 確認用無音動画。タイトル開始前のマップ、全文表示、文字消去後のマップを含む。ゲームのBGMを消したという意味ではなく、今回の録画に音声を収録していない。
- `native-01/title-comparison.png`: 原版の独立タイトル画面と180-update候補のマップ上タイトルを左右に配置。元画面のpixelは無加工・等倍で、外側のラベルと枠だけ追加。

動画は実capture212枚を2VSyncごとに取得し、30fpsで再生する約7.07秒のMP4。60 emulated VSync/秒とみなす表示上の仮定であり、実機の経過秒数を測定したものではない。補間・合成フレームなし。元のpixel・frame metadataは凍結して保持している。

## 媒体と既存機能の保全

既存統合版に対する差は9 payload bytesのみ。

- EXEの3か所・計8バイト：局所背景skip、map描画bit保持、専用タイトルvoice enqueue呼出だけのNOP。
- `THIRD/MAP_EFF.BIN`のoffset1AC5・1バイト：delay102→180。fileID22、LBA232428、53,889バイトのrawfileであり、圧縮・再圧縮・再配置なし。
- 変更sectorは230044、230342、232431の3個。全246,255sectorを比較し、他sectorは完全一致。header/subheader/paddingは保持し、EDC/P/Qを別実装でも照合。
- 71個のUI map、元font90,112バイト、opening callback416バイト、既存SCE変更を保持。

起動時に自然ロードされたEXE payload全体を候補と照合し、タイトルjob起動時には自然ロードされたMAP_EFF全53,889バイトを候補と照合した。F風atlasの自然decode6回、UI mapの自然decode27回も期待内容に一致。

既存opening observerでは、自然ロードされたcallbackとscenario、2387回のcallback entry/return、R1二重更新経路、従来のskip入力経路を確認した。

ビルド前のhelper import名不足は出力作成前に検出・修正し、失敗logを保持した。ゲーム起動の失敗や2回目のcold bootはない。

## 180更新と表示

Third側のcounter consumerでdelay operand180、初期counter179、179回の減算178→0を記録。load10302Fから次のjob命令10482Fまで180VSyncだった。F側のconsumer番地をThirdへ流用せず、Thirdの80060004／8005C5E8／8005C5F8を照合している。

実画像ではtitle開始+240F、+300F、+330Fでマップ上の全文が明るく見える。これら3標本の最初と最後は90VSync離れている。正確な可読開始・終了や主観的な読みやすさの合格とは扱わない。180はFのdelay operandと同じ値であり、演出全体・全文可読時間までFと等しいという主張はしない。

## 下流と音声の照合

- 専用title voice command0D017001は0回。voice handlerの戻り値6001、共有queue idle判定は維持。
- map/title境界以降のその他のsound command列は、先の8バイト原版比較で確認した候補と一致。BGMのplay/volume処理も進む。波形・聴感の確認ではない。
- signal14→15→cleanup4→0、元タイトルVM復帰1回を確認。
- 生成16件＋既存9件の配置slot、値、前値、引数PCが原版比較と一致。全25件はJAL delay slot後のcallee入口でstore反映を確認。
- unit/raw/stateの連続7656バイト（8019A218..8019C000）が、イベント呼出・復帰・map loop setup・最終の4地点で先の原版一致状態と完全一致。
- map palette512バイトはタイトル前・全212動画標本・復帰・最終まで不変。
- 開始event call80010CC8→8001710F→return80010CCDを保持。
- 最初の84/00 setup（引数PC80010D03）の直後にhostの○overrideを解除し、次VSyncで停止。game側のpressed/held値もそれぞれ0だった。

84/00はcursor/scroll setupであり、正確なhardware入力許可flagの特定ではない。host overrideとgame側の入力latched stateは別々に記録した。

## 範囲

第1話、1つのcontroller schedule、1回の自然cold bootだけの検証。全話、cancel/skip全経路、save/load、実機互換性の合格とはしない。専用voice handler変更は他selectorにも作用するため、今回の結果を全話へ一般化しない。全RAMは一致せず、render/scratch/timingの差は残る。

この成果は自己作成コード・hash・最小限のdecoded factsのみ公開対象。元bytes、媒体、snapshot、画面、動画はprivate側に保持。CHD/ZIP作成やゲームimageの外部uploadは行っていない。
