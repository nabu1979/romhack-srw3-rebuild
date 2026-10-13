# タイトル確認動画の時刻訂正

## 訂正版の結果

原版と既存title/native cache媒体を各「画像取得なし／全VSync取得あり」で新規起動した。計4起動、原媒体と本人saveへの変更なし。取得時点の全3365／3205枚を保持し、元のguest周期 **16934400/282199 fps（約60.0087）** で等間隔に表示した。音声は同じrunのPCMを44.1 kHzのまま使用し、速度・音程・無音区間を調整していない。

|条件|guest秒|PCM秒|wall秒|取得枚数|
|---|---:|---:|---:|---:|
|原版OFF|56.058522|56.050000|56.895374|0|
|原版ON|56.058522|56.030000|56.983220|3365|
|改造版OFF|53.392242|53.370000|54.165108|0|
|改造版ON|53.392242|53.370000|54.201587|3205|

ON/OFFで各媒体のguest cycles・title開始終了・通常終端が一致。取得による追加wall時間は原版87.85 ms（0.154%）、改造版36.48 ms（0.067%）。1対ずつの比較であり統計的上限ではない。全画像の連続番号、保存byte数、最終動画の全PTS/packet duration等差、全frame数、AV全decodeを確認した。

最終動画は次の2本を非公開Driveへ新規保存し、全byteの再取得hash一致を確認した。旧2026-10-12版は保持している。

- 改造版: `srw3-title-native-cache-game-audio-corrected-20261013.mp4`、8453765 B、SHA256 `9909565820f1108a2cc0699b6041597421a5157b13a0763b1361478a456d1202`。映像53.408907秒／音声53.370000秒。
- 原版: `srw3-title-original-game-audio-evenframes-20261013.mp4`、10177764 B、SHA256 `ca64aabf28c1b618ccc80b5d583cdb821904383bb1d1a4221c7296b4b2b38d05`。映像56.075186秒／音声56.030000秒。

音声終端は元PCM sample数と一致し、映像との終端差は39／45 ms。最後の1画像表示期間も含み、尺合わせで隠していない。短期のPCM−guest残差幅は約33 ms、実wallでは約1.5%遅い。これは演出・音楽・滑らかさの表示確認用であり、wallでの1倍実行・sample-exact同期・underflow不存在・PS1実機性能を保証するものではない。

初回encodeではvideo用time base指定がaudioにも適用され、AAC終端が約19／11 msずれた。初回を未採用として保持し、`-enc_time_base:v`とaudio packet検査へ修正。同じraw/PCMから再encodeした最終版だけを採用した。ゲーム再起動、音声伸縮、旧画像列のCFR水増しはしていない。

## 旧動画から分かったこと

2026-10-13、納品済みのタイトル/native cache動画に不均等なフレーム時刻を確認した。動画の時刻設計が見た目の揺れに寄与する。この動画からゲーム本体のframe rateが安定／不安定のどちらかとは判定できない。

元の動画は56.710秒・1600 frames、平均28.214 fps。1599間隔は10 ms:15、20 ms:42、30 ms:718、40 ms:726、50 ms:91、60 ms:6、末尾220 ms:1。r_frame_rate=100/1は10 ms刻みの時刻表現であり、ゲーム100 fpsの測定値ではない。`old-video-audit.json`は納品MP4を再取得し全byte hashを照合してからffprobeで再測定した集約。`audit_video.py`で再生成できる。

旧収録はGPU::Vsyncを2回に1回撮ったスクリーンショット列であり、画像時刻をその瞬間のSDL PCMファイル位置から作った。441 samples/44.1 kHzの10 ms粒度をそのままVFRへ採用したため、guest VSyncが等間隔でも動画の間隔が等間隔にはならない。PCM位置同値かつ同一画像の4組だけを束ねた。撮影対象の偶数VSyncには欠落がなかったという旧集計は、間の未撮影VSyncやゲームの更新頻度の保証ではない。

音声は同じrunの実SPU/CD mix。旧rendererに音声のtempo調整はない。PTS誤差0とdecode PASSは、採用したPCM時刻表に沿って有効な動画を生成した検査であり、自然速度・滑らかさ・game eventとの厳密同期の検査ではなかった。この点を訂正する。

旧集計の同じ両端はwall 59.748687492秒、PCM56.48秒。約3.269秒差があり、画像のPTSをPCMへ合わせるだけでは自然速度を検証できない。現在の復旧環境では当時のraw PCMと個別時刻表を見つけられず、rawからの詳細再検査は未実施。MP4を単にCFRへ再符号化しても失われたVSyncは戻らない。

## 保存済みnative証拠への影響

旧[統合報告](../native-title-cache-integration/REPORT_ja.md)のAは既にcacheとhost表示を使用した版で、無改造原版ではない。A/Bでguest VSync・cycles、標本画素と配置等を比較した限定結果は保持する。今回の問題は、それを滑らかな自然速度の音付き動画として示すための録画条件が十分でなかったこと。

旧動画のSHA256は `dc03be8b623b70e3d4fb2d7716f12cc0e770180a881ddf85c2f36d19232cf0b8`。旧ファイルは削除・上書きしない。

## 再検証

原版Aと、旧manifestのBIN/EXE/CUE/jobのhashを再現したタイトル/native cache Bを比較する。現在の戦闘診断媒体は使わない。媒体復元と原本不変は`media-restoration.json`に集約する。

時計を入力VSync、guest cycles、単調wall、実PCM sample位置に分け、まずAの画像取得なし／ありを比較する。新方式は毎VSync rawを取得し、画像変換・encodeは終了後に行う。元の重い監視やper-frame PNG/JSON出力は外す。音声の速度変更、無音除去、尺合わせによる整合の演出は行わない。実測は冒頭の結果と`recording-summary.json`に記載した。

事前に置いたwall速度1%・PCM残差20msのgateは、録画系を調べるための自作診断基準であり、本人の演出確認要件ではない。不合格結果は保持する。全VSyncの新規画像を固定guest周期で表示し、同じrunのPCMを速度変更なしで併置した訂正版は、frame欠落と大きな同期ずれがない場合に表示確認へ用いる。壁時計1倍実行、実機の性能、sample-exact同期の合格とは別に扱う。

## 再現・境界

自己作成コード、集約値、hashのみを保存する。元媒体・BIOS・RAM・音声・画像・個別時刻列は含めない。動画の再監査には非公開の同一動画、再録には提供済み原版と既存の検証済み工具が必要。原ゲームの再解析、戦闘adapter、停止中のTIM/native skip解析へは広げない。

## 自作検査の入口

- `python -m unittest discover -s . -p test_clock.py -v`（10 tests、通常/-Oとも一致）
- `python -m unittest discover -s . -p test_audit_video.py -v`（6 tests、通常/-Oとも一致）
- `python encode_preview.py --test-rgb-only`（8基本色/bit15と全65536wordのscalar照合）
- `audit_video.py VIDEO OUTPUT_JSON`は納品MP4のPTS分布だけを再検査する。guest性能は推定しない。

`run_bench.py`等は本人提供入力と検証済みRedux資材を所定のprivate構成へ復元して使用する。repo単独で原ゲーム起動はできない。収録コードは受動読取と通常controller入力だけで、game RAM/register変更・snapshot復元は行わない。固定sceneの記録専用で、一般操作の検証器ではない。公式API/clock根拠は`api-sources.json`。詳細event列・raw PCM・全frameは非公開の再生成入力として保持し、ここへ転載しない。
