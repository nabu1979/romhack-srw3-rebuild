# PS1 第1話・日本語タイトル 実映像＋実音の連続確認

## 結果

- 追加のゲーム起動は1回。ブリーフィング会話からマップ上の「第1話／暗雲」、ユニット群と導入会話、最初のマップループ設定直後までを連続収録した。
- 映像54.93秒、実音54.92秒。映像・音声の長さ差は10ms。MP4の全デコードに成功。
- 完成動画: `briefing-map-japanese-title-game-audio.mp4`
- SHA-256: `e2a6ef31ab0603d6d314ad1eb5895d7bb94789f8e4405672b4e0cd09d1a525a4`
- サイズ: 8,604,492 bytes。H.264 level 4.2 / AAC stereo 44,100 Hz。
- ゲーム映像・PCM・動画はprivateに保持し、公開ソースへ混ぜない。

## 実音と同期

同梱SDL3のdisk backendを使い、同じPCSX-ReduxプロセスのSPU/CD混合後出力をF32LE stereo 44,100 Hzで記録した。BGMログを音声と見なしたものではない。合成音・後付け音楽は使っていない。別の生成トーンfixtureは録音経路の検証専用で、動画には使っていない。

各スクリーンショットの前後でstdioをflushし、PCMファイルのbyte/sample offsetとCLOCK_MONOTONICを採取した。映像9000～12284VSyncの1643枚を2VSyncごとに欠番なしで保存し、隣接captureの実測PCM offset差をVFRの表示時間にした。60Hzの仮定による音声合成は行っていない。元320×232画面を3倍nearest-neighborで拡大した。区間内cutや中間画像の補間はない。最終captureの保持時間をコンテナに表すため、その同じ画像を末尾に1回繰り返した。

- 完成区間のPCM sample range: 6,612,795～9,034,767（終端はexclusive）。
- 音声RMS: 0.111867。title区間を含む全5区間で非ゼロ波形を検証。
- SDLの出力periodは441 samples=10ms。fixtureでflush前の滞留は最大3528 bytes、flush後は全件441 samples単位だった。
- 実録画のscreenshot前後の最大host時間幅は2.708128ms。前後のPCM offset差は最大441 samples。
- 隣接映像の実測音声時間差は20～60ms。capture窓のwall時間59.692823356秒に対し、PCM時間54.71秒。PCM offsetに追従するため、host側の非実時間進行を60fpsで決め打ちしない。
- 同期は出力音声clockに対応する近似。10msの出力粒度と実測capture幅を示しているが、host schedulingやguestからmixerまでのqueue遅延に厳密な上限は付けていない。sample精度のゲームイベント同期・実機と同じ遅延は主張しない。音声の聴感レビューは未実施。

## ゲーム側の検査

原本メディア、既存生成メディア、参照save、AppRun、OpenBIOS、既存prototypeソースは変更していない。RAM上の英語sprite13/22/24のwidth/height合計6bytesだけを0にする既存候補を使った。PC/GPR操作、save-state復帰、GPU注入、外部EXE実行はない。

通常Pythonと`python -O`で、自然ロードされたEXE/job、6bytesの差分、日本語領域・map palette、既存nativeと一致するevent境界とゲーム状態、16+9の配置、event return、入力解除、最初のmap loop設定を検査してPASSした。恒久的なnative媒体パッチの完成・採用を意味しない。

完成MP4から画像を再抽出して目視し、開始のブリーフィング、22.98秒の日本語タイトル、46.64秒のmap上ユニット群、末尾の自軍群を確認した。末尾はmap cameraが右上へ寄り橙色領域が残る既存native同値画面であり、カメラが落ち着いた操作可能画面までの確認ではない。区間内の11800/12000/12200Fでは橙色領域のないmap上にユニット群が表示される。

## エンコード修正の履歴

1. 初回は全decodeできたが、最後のcaptureの保持時間をvideo durationへ正しく渡せず、video54.710023秒/audio54.92秒で検査不合格。`encode-01-*`に保持。
2. 終端duration修正とframerate上限指定を同時に入れた試行は、FFmpeg 7.1の`-r`とVFRの組み合わせで起動時に拒否。`encode-02-av-encode.log`に保持。ゲーム起動・再録画は行っていない。
3. VFR時刻には最終PTS54.92秒まで存在したが、B-frame並べ替えを含むMP4のstream durationが54.75秒になり長さ検査が拒否。`encode-03-*`に保持。
4. B-frameを無効にした最終版はvideo54.93秒/audio54.92秒、差10ms、全decode、track検査にPASS。これ以降再encodeしない。

## 主な再検査用ファイル

- `public/run_preview.py`, `public/observe_native.lua`: 既存候補から分離した1回の収録runner。
- `public/render_av.py`: PCM offsetを使うVFRと実音のmux。
- `public/test_sdl_disk.py`, `public/test_sdl_disk_timing.py`: 同梱SDL経路の小fixture。
- `public/derived-source-provenance.json`, `public/source-references.json`: 派生元hashと公式source参照。
- `private/av-01/run.json`: 実行情報と全保護入力の前後hash。
- `private/av-01/av-validation.json`, `ffprobe.json`, `av-decode.log`: 完成動画検査。
- `private/av-01/gameplay-validation-final.json`, `gameplay-validation-final-optimized.json`: ゲーム側通常・最適化実行検査。
- `private/av-01/frame-audio-timeline.json`, `audio-phase-validation.json`: 実測同期と区間ごとの波形検査。
- `private/av-01/encoded-contact.png`, `unit-display-contact.png`: 実動画と連続採取内の目視用画像。
