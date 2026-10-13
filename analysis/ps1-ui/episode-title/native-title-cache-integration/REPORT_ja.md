# 英語title削除・短fadeとnative cacheの統合

## 結果

**第1話の固定1経路で採用表示をnative化できた。表示host書込0、自然起動からunit配置後の通常終端までPASS。**

Aは既存cache candidate07＋採用済みhost表示、Bは同cache＋native表示である。Aの凍結hash・媒体・BIOS・入力・停止条件を再確認した。今回の新規game起動はBの1回だけで、原媒体・本人save・既存runは不変。

- briefing終端直前→日本語map title→unit配置の連続1603 capture（frame9000～12204、2 VSync間隔）は、A/Bでraw byte・RGBとも全件一致。crop/maskなし。title相対205枚・7境界も全件一致。
- English15体は生成時から非描画。renderer判定1503回・描画通過0、C4実行とcommit各15回。日本語title・元root95 node・36 enqueue・hold180更新/179減算を保持。
- 12 decodeの277353 Bを今回再読して全byte照合。これとは別にjob全53889 Bを比較し、意図した2 B以外は一致。
- VM/sound/BGM/配置順、25 units、4境界各7656 Bのgameplay領域、title音声待ち・voice/cleanup、入力解除、通常終端を確認。
- cache全2048 Bは終端でAと同一。host cache/code/data書込、PC/GPR書込も0。

## 最小native差分と寿命

短fadeは3 siteだけをguardし、元18/17/18回を採用済み3/2/3回へする。命令のruntime差替えはしない。対象address・command・operand・depth・state・map/selector・CD/overlay条件が外れれば元経路へ戻す。handlerの元callee-saved復元と通常returnを実確認した。

追加helperは360 B、予約400 B（末尾40 B zero）、追加fade stack0。既存cacheのmetadata64＋helper1832＋padding88＋tail64は変更せず、その直後 `[8015E174,8015E304)` を専用ownerとする。heap base8015E304、size99D00、上端801F8004を維持し、元baseからの16-byte相対alignmentも保持。

元BSS先頭 `[8013BE70,8013C000)` の400 Bを起動前carrierとする。元BSS/RA書込を空きと誤認せず、copy前は専用ownerとして100 read/storeを監視。120 B bootstrap（既存128 B枠内）がcache480 word→title100 word→FlushCache→元entryへ戻り、元BSS100 word clearの後にcarrierを解放する。SP/RA、clear幅・順序・PC、copy後code360 B hash/zero40 B、heap初期化後から終端までの保持を確認した。

Englishは元の6 B geometryゼロ書込を再現せず、既知jobの2 siteだけをC3→C4へ変更する（file offset1BCE/1CA8）。共通scriptが3種のEnglish spriteとtrailを扱う。描画bitだけをOFFにし、task生存・進行・元cleanupを保つ。resource寸法・packingを変更せず、English専用codeは0 B。RAM表現がAと異なることを全RAM差から除外していない。

既存cache媒体からEXE330 B＋job2 Bの変更。raw5 sectors/1048 B（parity含む）、追加sector0。全246255 sectorsを再読し、他sector、ISO各record/LBA、CUE/pregap/audioは不変。独立EDC/P/Qと再生成EXE/jobも一致した。

## 実native費用と録画の区別

|区間|A/BのVSync|B−A guest cycles|
|---|---:|---:|
|cache window|491 / 491|+8|
|black-focusまで|329 / 329|−22|
|focus後sound待ち|162 / 162|+30|
|title|408 / 408|+17|
|coldboot→通常終端|12204 / 12204|−15|

bootstrap追加は1410 cycles（title copy1400を含む）。fade shimは46が2回/282 cycles、47が1回/137 cycles。handler全呼出数6/2とは別の計数である。総差を個別処理の単純加算や一定費用とは扱わない。以前のcache48 VSync短縮と今回の表示native化を混同しない。

録画/監視を含むhost時間はA222.754秒、B222.604秒で、native性能の指標にはしない。guest値も固定Reduxであり実機速度の保証ではない。

## 確認用の実音声動画

**2026-10-13訂正:** 以下は旧VFR動画の生成検査であり、自然速度・滑らかさを保証する検査ではなかった。2 VSyncごとの画像を10ms粒度のPCM位置へ結び付けたため、実納品は主に30/40msの不均等間隔となった。旧rawは現在の復旧環境では未発見。新規の全VSync収録・元音声無伸縮の訂正版と、約33msの同期残差／wall遅延の限界は[録画時刻の訂正](../recording-correction/README.md)を参照。「画面変化の省略0」は取得済み画像列内の処理であり、未撮影の中間VSyncを含む保証ではない。

無cutの1本を非公開保存用に作成した。実PCM56.700秒、video56.710秒、H.264 960×696・AAC stereo44.1kHz。音声は同じrunの実SPU/CD mixだけで、追加BGM・音声差替え・画像補間はない。video/audioの厳密全decode、ffprobe、PCM offsetに対するencoded PTSを検査した。

元1603 captureは不変。PCM位置同値の4組はすべて同一画像、最大group2、逆転0だったため、表示時間0の重複4件だけencode時に束ねた。画面変化/音声sampleの省略は0。異画像の同値と時刻逆転は拒否する。

PTS対観測PCM誤差0、callback粒度10ms、最大screenshot bracket2.708087ms/441 samples、末尾hold220ms。guest→mixer latencyとhost schedulingの厳密上限は未証明。AACは非可逆であり、sample-exactなgame-event同期やA/B聴感同等性を主張しない。同じ連続区間の原PCMはA55.800秒/B56.700秒、RMS0.112958/0.111969で、長さ/hashの実差を正規化で隠していない。

動画SHA256: `dc03be8b623b70e3d4fb2d7716f12cc0e770180a881ddf85c2f36d19232cf0b8`（7652855 B）。媒体の再配布は不要。

## 限界・保存

whole RAM差は7境界で296～635 B。常設code/heap/job/geometry表現と未分類差を含め、全RAM同等性・全owner安全性の証明にはしない。shared English jobの他scene、retail BIOS、実機、reset/reload/save-stateは未検証。

fade model42 cases、bootstrap12 cases、対象Lua callback21正負casesを検査。fade/bootstrap/analyzer/連続比較の通常/-O結果は一致し、独立再読も一致した。fallback modelはhandler中の入力固定が前提で、IRQ中のglobal argument変更は未証明。実IRQ32件はすべてhelper入口前active0・card_fast returnで、helper内部IRQ通過の実証ではない。

未実行freeze01・初期build/preflight失敗・旧監視sourceを保持した。carrier境界跨ぎ監視とLua連結誤記を修正し、exact callback実行test後にfreeze02だけを起動。compiler-only3 processesは全てguest cycles0。動画の初回strict timestamp preflightも保持し、媒体/gameの再実行はしていない。

公開対象はPUBLIC_SHA256SUMS.jsonのallowlistのみ。採用した自作code、集約、hash、この報告に限り、per-frame/個別call列、原媒体/BIOS bytes、RAM/raw trace、画像音声、絶対private path/URLは含めない。詳細証拠と未採用案は非公開で保持する。

## 再現の入力条件

repo単独では原版を必要とする検査や自然起動を再現できない。本人提供の同一PS1素材と、先行native-cacheのbuild02・frozen07・candidate07、および固定Redux/OpenBIOSと使い捨てcard入力を、既存手順の対応する作業構成へ復元する。builder/model/analyzerは期待hashが違えば停止する。公開summaryは集約であり、詳細の再照合には非公開の凍結run、RAM・PCM・captureが必要。公開codeから詳細を再生成できるが、生成した詳細の外部保存を許可するものではない。
