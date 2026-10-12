# 導入テロップ＋F風会話枠のnative統合試遊候補

## 結論

**固定1案の統合はPASS WITH LIMITS。1回の自然cold bootで導入テロップ、既存START skip、上下の代表会話、両枠close＋120 VSyncまで到達した。** 今回は次のprivate試遊版候補であり、全機能完成版・実機検証済みとはしない。追加emulator runは0。

## 固定媒体

- 導入版EXEの実変更323Bと枠版69,682Bは、実変更集合・所有範囲とも衝突0。統合EXE長1,230,848B、header不変、実変更70,005B。
- 導入callback416Bは既存v3と完全一致。scenarioは既存のナレーションredirect6Bだけ。
- font90,112Bは元と完全一致。全71mapsを独立decoderで照合し、resource0以外70maps decodedは不変。
- fresh媒体の52sectorsのみpayload/EDC/P/Qを更新。全246,255sectors比較、変更sectorの元/候補EDC/P/Qを独立encoderで照合。header/subheader、他file、pregap/audio不変。
- BIN SHA256: b6601c21660834f73426fae91face69429d24d188eae3be1e982686fabac1a4a
- EXE SHA256: 5e971df4b44a5d6cf75644d0b0df42270dc79d3fa03c38c016c389526255cd84
- 原本・参照媒体・本人saveは不変。実行用cardは専用copy。外部EXE起動、snapshot復元、PC/GPR/RAM注入は0。

## 同runの導入と会話

既存入力scheduleを維持し、R1をf6200–6260、f8400–8450に追加。STARTはf8430–8445、会話CIRCLEは元のschedule。自然EXE全payload、自然scenario selector1 block、atlas2回・GPU upload全448tiles、map decode16回を確認。

- 導入entry5670、callback開始6077、2387callbacks/2447logical updates/60extra updates。R1保持による追加update、解除後通常速度、R1＋START時のskip優先を観測。
- native callee-save/stack/return、1callback1renderer、ナレーションrequest0、BGM制御を検査。skip前2382logical statesとsubVM flowは既存cold-boot referenceと同じlogical ordinalで一致。
- START受理8430→cleanup8495→次VM8496を実測。任意frame補正をせず、以降を同じ絶対frameで比較。
- 上下close10202、終了10322。顔setup10回、対象map16回、非対象競合0。
- 全119captureを検査。導入中8組は会話枠非activeで、時間変化として別記。うち6組の画素が変わり、残り2組は同じ。画像差を削除して119組完全一致とはしない。
- cleanup後111組の全画素は既存枠nativeおよびRAM候補と完全一致。全active枠182（上93・下89）のF外周1,070,524opaque画素、顔291,200画素、文字色分類182,005画素の差0。非bank7palette、顔geometryも一致。
- cleanup後34,380primitiveは既存枠native/RAM候補と完全一致。原版と24,140件同一、10,240件は枠UV/CLUTのみ。文字を含む非枠primitiveに追加差0。

## 隠さない差と限界

1. U+28からの8192B採取bufferは118/119組一致。非activeのf8535だけ8156B差がある。同frameの全画素・metadata・palette・UIは一致し、会話active時のraster差は0。bufferの内訳は62zero/57nonzeroで、このbuffer一致を全文字の証拠にしない。rawfont、font pointer、実文字色画素、非枠primitiveを併用した。非active buffer差の正確な原因は未分離。
2. 起動以来累積CLUT LoadImage回数は8027→7999（−28）。境界後は両方1560回、境界前6467→6439。差は前半に限定されるが、R1追加とナレーション除外のどちらに由来するかまでは分離していない。この累積値を別記したうえで、境界後11,109eventを比較。
3. 上記累積値を除く境界後eventのゲームstate等は同じ。非同期PC sample差645件（state_change636、controller7、map_change1、progress1）は別計上。命令lockstepとはしない。
4. resource0/bank7は起動時から全体置換され、旧resource fallbackなし。Fの顔画像への交換、全話・全画面、実機、title/battle変更との統合は未検証。今回の代表会話のみの有限検証。

## 再現と公開境界

- 15testsを通常/-Oで合格。衝突、長さ、patch hash/範囲/重複、最後のactive下枠外周・顔・枠外・文字色の各負対照を拒否。
- 最終解析の通常/-O JSON完全一致。再解析だけならanalyze_integrated.pyを使い、run_integrated.pyは実行しない。
- 最小bytepatchは12,147連続差分/83,398新bytes、896,185B。privateに保存し、全媒体をhash sinkへ再生して統合BIN hashと一致。再生のための追加媒体・CHD・ZIPは生成していない。
- patch ZIPのallowlistはprivate bytepatch JSON、公開apply_patch.py、配布用README/checksumsのみ。原BIN/EXE/SCE/CUE、font/assets、画面、RAM、card、traceは入れない。
- 公開対象は自作source/tests、数値/hash evidence、このreport、manifest/checksumsのみ。素材・bytepatch JSON・RAM・画像はprivate。
