# 第1話タイトル前後の短い暗転: 限定RAM試作

## 結果

第1話の短い暗転・減光3箇所だけを対象にした、1回のcold boot試作が正常終了した。宇宙mapと日本語「第1話／暗雲」を維持し、タイトル前後の再暗転が観測されなくなった。原タイトルjobの95ノード、36 enqueue、180 VSync hold（179 decrement）、signal・cleanup、後続25配置、event継続は保全された。

対象命令は次の3箇所に限定している。

| VM命令先頭 | 引数ポインタ | 原命令 | 候補handler call数 |
|---|---|---|---:|
| 80010C7D | 80010C7E | 70 46 10 | 3 |
| 801C182E | 801C182F | 70 47 10 | 2 |
| 80010C8F | 80010C90 | 70 46 10 | 3 |

元の短fade区間は18・17・18 call。候補は3・2・3 callで、合計45回のVM yieldを削減した。タイトル開始は10139→10124F、title returnは10562→10532F、event callは10852→10807Fとなった。最終map loopは原と同じ12283F、停止は12284F。後半の固定フレーム入力待ちが途中の45F差を吸収しているため、動画全体の45F短縮とは主張しない。

初回ロードを含む長い黒区間9580–9960Fは変更しない。候補の全1643枚の連続captureに存在する完全黒は、この区間の191枚だけだった。最初のpatchより前の561枚は原captureとpixel完全一致。短fade区間10122–10538Fでは完全黒0枚、対象前後の平均RGBは約15.1–15.3を維持した。

## 原処理の契約

- 80155800のbit0は表示ON/OFF。80068DFC→80104A34からGPU display maskへ渡る。
- bit13（0x2000）が一時fade paletteのuploadを選ぶ。1ならRAM 8019E000–8019FFFFをVRAM y480–495へ転送、0なら通常のpalette pointerから0x4000 bytesをy480–511へ転送する。
- 70/46はC000側の有効色をE000側へ生成し、初期coef256から16刻みで減算する。実際の最後の生成はcoef16。終端でcoefを0にするが、coef0の再生成はしない。
- 70/47は黒への補間を進め、終端でbit13とdisplay bit0をclearする。
- 従って単純な3命令skipは、後段のE000 palette準備を欠く。coef0への置換も原terminal paletteと一致しない。
- 70/3C・3Dは別のbrightness byte（80155804）を操作するもので、この契約の瞬時代替命令ではない。

## 採用した試作境界

原handler内の次の5 wordを、対象callsiteの各handler呼出し中だけ一時変更した。各returnで元wordへ戻し、8回すべて正常restoreを観測した。

| RAM命令位置 | 原word | 試作word | 意味 |
|---|---|---|---|
| 800D99B8 | 10400004 | 10000004 | 46でdisplayがONでもpalette準備へ進む |
| 800D99D8 | 34822000 | 34820001 | 46で表示ONを保持し一時fade uploadを立てない |
| 800D99E0 | 24020100 | 24020010 | 原46のterminal coef16を原loopで生成 |
| 800D9C28 | 90430001 | 24030100 | 47のcoefを最初のcallで256に到達させる |
| 800D9C58 | 2403FFFE | 2403FFFF | 47の終端で表示OFFへ落とさない |

46のphase 0→1→2、47のphase 0→2、および原return値0/6002をそのまま通す。PC/GPRを書き換えず、原palette生成loop・終端処理を利用している。

guardは、引数ポインタ・元の3命令bytes・selector1/map1・VM depth0/3・map表示・overlay無効・CD pending0/state2・呼出し順序と回数・元instruction wordsを確認する。47は原root jobとhold完了後だけ、後段46はtitle return後だけ許可する。重複、入れ子、不正phase、原word不一致は停止する。

変更範囲は5命令=20 byteアドレス、そのうち実際に値が変わる固有byteは10。patch/restoreは44 word書込み=176 byte書込み操作（値が変わるbyte操作80）。従来の英字sprite非表示6 byteを別に維持し、合計182 byte書込み操作。元媒体・EXEファイル・job asset・入力saveはすべてhash不変で、常設のnative media patchではない。

## 検証

- 原EXE hashを固定した限定MIPS命令モデルをnormal / Python -Oの両方で実行し、出力一致。
- 同一source paletteに対する46終端と47→46終端のpalette/flags一致。
- 原観測の最終sourceを与えると、観測されたE000側8KBを全再現。原17F中にmap palette bank193の15色が回転するため、時間の異なる候補へそのanimation phaseまで一致を要求しない。
- 負対照としてcoef0、後段46のpalette再構築skip、47の表示OFF維持を検出。
- 実行source hashはrun.jsonと一致。全7 RAM checkpointで5命令の元wordを確認。
- title job 95ノード、36 enqueue、全main VM fetch順序、25配置の値・順序が原と一致。
- 4境界（event-call / event-return / loop-setup / final）のgameplay state 7656 bytesが原と完全一致。
- map先頭512-byte palette維持。before-titleとevent-callの派生palette banks256–271が原と一致。日本語を含むsprite定義全体は従来の6-byte英字非表示試作と一致。
- 連続画面を視認し、日本語タイトルとmap維持、title前後の再暗転なし、後続unit表示を確認した。

初期の静的モデルはPython assertを使っていたため、-O検証として不十分だった。runtime harnessへは利用していない。最終版ではすべて明示例外へ変更し、固定EXE digest gateを加えた上でnormal/-Oを再検証した。実行中のobserver/runnerは変更していない。

## 映像・実音

`../private/short-fades-01/briefing-map-japanese-title-game-audio.mp4`

- ブリーフィングから初回unit表示まで、長黒も含めて途中cutなし
- 1643 capture、960×696、nearest-neighbor 3倍
- 同じcold bootから取得した実ゲームPCM、F32LE / 44100Hz / stereo
- 動画54.93秒、音声54.92秒、差10ms、ffmpeg全decode成功
- 各captureの実PCM offsetを用いるVFR。実機相当60fpsやsample-exact同期を仮定しない
- 新曲追加・合成音なし。主観的な聴取検証はしていない

動画SHA256: `5d9cb4c30302ff0f25e71dd181529f25ae4d97d142fd0b40d5ce9367cc0a9885`

## 範囲の限界

第1話・単一cold boot・固定入力1本のRAM prototype。恒久媒体patch、全話、skip/cancel、save/load、実機は未検証。画面は2 VSyncごとのcaptureで、単独の未capture frameが黒くならないというpixel証明はない。ただし対象handlerの全yieldでdisplay ON / fade upload OFFを観測した。

長いロード暗転の安全な短縮は別課題で、この試作では触れていない。

## 再検査

静的: `python public/check_fade_model.py` / `python -O public/check_fade_model.py`

既存runの読取検査: `python public/validate_short_fades.py private/short-fades-01 --output <fresh-output.json>`

追加cold bootは行わず、既存成果は次を参照する。

- `public/static-validation.json`
- `private/static-normal.json` / `private/static-normal.log` / `private/static-optimized.log`
- `private/short-fades-01/run.json` / `events.jsonl` / `fade-validation.json` / `av-validation.json`
- `private/live-final-normal.json` / `private/live-final-optimized.json`
- `private/short-fades-01/fade-contact-sheet.png`
