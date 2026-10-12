# 索引cache A/Bの残存RAM差分分類

## 結論

完了済みの同じA/B、7つの意味境界だけを再読込した。新しいemulator起動・game/RAM書込みは0。全RAM差分675–1,524 bytesを一切除外せず再集計した。

最大の差分は、原EXEが使う**64枠×96 bytesのGPUソフトウェアcommand queueとそのcursor**だった。7境界とも、各run内部でread/write cursorが一致しており、queueは空。各64枠のcallback値も、原EXEの同じ2種類のGPU転送関数だけだった。enqueueがslotを再利用し、consumeがcursorを進める実装と一致するため、異なる空queueの残留内容として具体的に説明できる。ただし、**空のsoftware queueはGPU/DMA完了や画面一致の証明ではない**。

音声・stack・未解決値を「時間差なので安全」とはしていない。native実装の承認や全RAM同一性の代わりにはならない。

## 7境界の集計

音声はvoice records、SPU register shadows、関連working stateの合計。clockは原EXEでproducer/consumerを確認したtimer、timestamp、profiling値。stack列は所有・登録の識別までで、内容の無害性を意味しない。

| 境界 | 全差分 | GPU queue | 音声 | clock | library stack | main stack | palette | その他 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| background-entry | 675 | 509 | 135 | 12 | 6 | 10 | 0 | 3 |
| before-title | 724 | 567 | 131 | 12 | 6 | 7 | 0 | 1 |
| title-return | 760 | 633 | 97 | 14 | 4 | 8 | 0 | 4 |
| event-call | 1,042 | 904 | 97 | 16 | 4 | 12 | 0 | 9 |
| event-return | 1,484 | 994 | 362 | 14 | 58 | 11 | 30 | 15 |
| loop-setup | 1,524 | 1,014 | 363 | 15 | 25 | 59 | 30 | 18 |
| final | 1,478 | 1,014 | 363 | 15 | 25 | 17 | 30 | 14 |

「その他」はproducer未追跡のclock相関値、後半で異なるrandom×frame由来の累積値、未分類を含む。詳細な非重複binは `evidence.json`。未分類だけの0–15 bytesを、未解決の全量と解釈してはいけない。

## 根拠の強さ

- **GPU queue：原EXE＋checkpoint値。** 初期化の6,144-byte clear、96-byte stride、64-slot wrap、callback/argument保存とconsumeを確認。slot内容の差はqueue位置・履歴の差として説明可能。描画履歴の同一性まで確認していない。
- **clock/profiling：原EXE＋checkpoint値。** VBlank増分、VSync取得、main loopの標本保存・iteration、CD/GPU deadlineとprofilingの更新を確認。7境界のVBlank差は観測frame差と一致し、前半48、後半80。timer fieldであることと、全consumerへの影響が無いことは別。
- **音声：原EXEの所有・consumerを確認。** 24個の54-byte voice recordsと16-byte register shadows、SPU registerへの読書き・flush、voice mask履歴を確認。これらは実際の音声生成状態。BGM dispatch一致だけではvoice phase、出力PCM、聴感の同一性を証明できない。「音声の時間位相差」は有力な説明だが、この資料だけで因果を確定しない。
- **library stack：原EXEの登録構造＋checkpoint値。** context capture後に専用stack topを設定してinterrupt entryへ登録する構造と、保存されたtopの一致を確認。従来のloaded-image binに入っていた4–58 bytesをこのstorageとして識別。main stack同様、全writer・live/dead判定は未検証。
- **palette：既存のanimated-bank同定＋今回の値の比較。** 後半3境界の30-byte差は、3組の5色が各組内でちょうど2位置回転したもの。色集合・組境界・順序を検査した。先行fade分析とも一致する。ただし今回、rotation producerのinstruction単位の追跡や全描画の一致はしていない。
- **未解決：安全扱いしない。** low-RAMの1–2 bytesはVBlank値に完全一致するがproducer未追跡。後半の2 bytesは乱数供給stubの戻り値とframe値を使う累積更新に対応し、下流での意味は未解決。別にmain/library stackの使用効果と0–15 bytesの未分類が残る。

## native follow-upへの含意

この資料は、既存の「残存CD要求・decode出力・25配置・選択したgameplay領域の一致」を覆す差を発見していない。同時に、game全体の非干渉を証明したわけでもない。

特にevent-callのheld inputは、既存metadata上でcontrolとcandidateが異なる。入力scheduleは同じ絶対frame基準でも、意味境界へ到着するframeが変わるためであり、その後の入力解釈まで完全同一とは言えない。音声stateとrandom/frame由来の累積値も、全RAM等価や全gameplay等価という主張を止める理由として残す。

native follow-upでは、既存のdecode/gameplay/event契約を保持し、software queue空とhardware完了を混同しないこと。今回のbinを無視範囲や許容差maskとして使わない。host-scriptの計測からnative helperコスト、割込み下での安全性、別scene、save/load、実機へ拡張しない。

## 再現・公開境界

`classify_differences.py` はstandard libraryのみ。元EXE、control/candidateの7 RAMとmetadata、private分類spec、先行aggregate evidenceを読み、public aggregateとprivate詳細を別々に新規出力する。EXE revision・source span hash・14 RAM hash・先行全差分数を検査し、重複範囲、長さ不一致、未知callback、空でないqueue、paletteの非循環変化を拒否する。具体address/range、byte値、個別callback値はprivate出力だけに含めた。

通常Python／`-O`で各8 tests成功。実入力の全件再現とcontrol/candidate入替の拒否も含む。private入力のない公開環境では実入力testだけを明示的skipする。公開物に原game bytes・trace rows・private絶対pathは含まない。
