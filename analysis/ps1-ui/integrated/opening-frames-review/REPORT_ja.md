# 導入テロップ＋F会話枠の統合・独立最小監査

## 結論

**PASS WITH BOUNDED LIMITS。固定componentの統合と、保存済み1回のnatural cold bootは今回の有限条件を満たす。** 監査による新しいgame runは0。実機、全話、全画面、全機能完成、全state同一は主張しない。

producerのPASS値を合格oracleには使わず、元EXE・各component・統合媒体・保存traceを直接読んだ。既存の独立native検査とraw CD/ISO検査を再利用し、今回の統合差分だけを追加した。

## 独立に確認した内容

- 元EXEから導入323B、枠69,682B、統合70,005B。実変更集合と所有範囲の衝突0。統合の各componentおよび対象外bytesは完全一致。callback416B、scenario redirect6Bは固定既存案と一致。
- 元font90,112Bと非対象70mapのdecoded内容を保持。font実体は0x80037fa4→0x80038148、pointerは0x80038144。map住所移動はaudit.jsonに全71entryを列挙。住所が同じとは扱わない。
- 全246,255 raw sectorsを比較。差分52sectorsのみ。payload70,011B、EDC207B、P8,123B、Q5,057Bが変化し、header/subheader差0。元/候補の変更sector計104件をbitwise EDC・独立RS syndromeで確認。他ISO files、padding、pregap、audioは不変。
- 保存runはBIOS reset 0xbfc00000から開始。EXE全payload1,228,800BとSCE selector1 block10,880Bを統合元から直接照合。実行source/hash、1回のlaunch記録、const RAM読取を確認。PC/GPR/RAM注入、外部EXE起動、snapshot復元なし。監査は保存記録とsourceの検査であり、別実行による再現ではない。
- 導入entry5670、callback開始6077、2,387callbacks・2,447logical updates・60extra updates。R1保持、解除、R1＋STARTのskip優先、callee-save/stack、1callback1rendererを独立に検査。ナレーションrequest0は制御eventに限定し、音声波形の検証ではない。BGM制御も一致。
- 実測cleanup8495→次VM8496。上下枠close10202→終了10322で120VSync、再open/入力押下なし。
- 境界後111標本は全画素が枠native/RAM候補と完全一致。各参照につき8,240,640画素。active枠182（上93・下89）のF外周1,070,524、顔291,200、文字色182,005画素に差0。非bank7 paletteと顔geometryも保持。
- 境界後34,380primitiveは枠native/RAMと一致。元と24,140件同一、10,240件は枠UV/CLUTだけ。bank3文字sprite5,348件は元と完全一致。文字の証拠は元rawfont、文字sprite、実画素の併用であり、zero rasterだけではない。文字色分類はOCRや全glyphの意味検証ではない。

## 差と除外を明記

1. 導入中8captureは別scope。6captureで画素が変わり、2captureは同じ。時間進行を変えた前半を除いて119画面一致とはしていない。
2. 起動以来CLUT転送数は8027→7999（−28）。境界後は1560→1560、境界前6467→6439。前半内の正確な原因は未分離。累積差を明示してから境界後11,109eventsを比較した。
3. 非active f8535の採取rasterは8192B中8156Bが異なる。全画面は一致。残り118/119bufferは同一で、active中の差0。両runともzero62/nonzero57、f8535は両方nonzero。90112Bの元fontと8192Bの採取rasterは別の証拠である。
4. 非同期PC差645件（state_change636、controller7、map_change1、progress1）を計上した。他の比較対象event fieldsは同じ。PCの全住所集合とcontroller7標本はaudit.jsonに列挙。例えばf8700は0x800fcfd4→0x800fea24。命令lockstepを主張しない。
5. resource0/bank7は起動時から全体置換される。全consumerや全GPU writerの網羅、元menuとのvisual同一、別機能との統合は今回の結論に含まない。

## 再解析・公開境界

- 独立監査は通常/-Oの両方で合格し、出力JSONはbyte単位で同一。
- 実入力に対する最小負対照7件を両modeで検出：不許可merge byte、導入component欠落、誤枠component、外周1pixel、顔1pixel、文字色1pixel、ECC P1byte。変更はmemory内だけ。
- synthetic merge testsは通常/-O各6件合格。独立source2件へのimport依存があるが、tests自体はprivate assets/traceを開かない。実入力監査にはprivate素材が必要。producerの15testsもprivate入力依存であり、public-only synthetic testsとは数えない。
- 入力2,794filesの前後SHA256とfile集合が一致。原本、producer公開物、固定build/run、参照traceは不変。
- 公開allowlistは自作source/tests、このreport、数値/hash JSON、manifest/checksumsだけ。素材、元trace、画面、RAM、EXE、媒体、bytepatch新bytesは出力にもrepositoryにも追加していない。

EXE SHA256: 5e971df4b44a5d6cf75644d0b0df42270dc79d3fa03c38c016c389526255cd84

BIN SHA256: b6601c21660834f73426fae91face69429d24d188eae3be1e982686fabac1a4a
