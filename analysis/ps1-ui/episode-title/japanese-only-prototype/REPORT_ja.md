# 左上英語だけを除く第1話RAM比較

既存native媒体を変更せず自然起動し、左上の「Scenario: 1」「THE OMEN」に対応する3個のsprite定義のwidth/heightだけを0にした。第1話限定の6-byte RAM比較であり、常設の媒体patchでも採用済み変更でもない。

## 確認結果

- group2のindices13・22・24だけが変更対象。他62定義、日本語の位置・字体・登場残像は不変。
- 元nativeとの同frame全212標本を比較。画面差分はx8..319／y5..50の英語演出範囲だけ。y64以降は全画素一致。登場中の日本語縦残像は残る。
- 元job program全53,889Bは同一。95個のroot/cleanup job node、36件の子job enqueue、180更新待ち、signal14→15→cleanup4→0を保持。
- 生成16＋既存9の配置とstore反映、開始event呼出/復帰、map-loop setupまで確認。選択したunit/raw/state 7,656Bは4境界とも既存nativeと一致。入力overrideを解除して次VSyncで終了。
- title中のmap palette、title/map境界以後のsound command列も同一。音声波形・聴感を確認したという意味ではない。
- 元媒体、既存native媒体、元EXE、元saveはhash不変。保存先は新しいprivate作業出力だけ。

## 起動回数とguard修正

計2回起動した。初回preview-01は191.49秒／10553Fで追加observer guardが停止。root終端10534F、局所return10551Fの後にgroup2がfirst=FFFF/count=0で正規解放され、旧定義領域の不変検査が寿命を越えていた。初回ログと実行ソースは保持し、通し成功には数えない。

再試行preview-02では不変検査をroot終端までに限定し、解放自体を別記録した。223.01秒／12284F、returncode0で予定どおり完了。snapshot復帰、PC/GPR編集、媒体再生成はない。静的集計のpalette範囲は元native checkerと同じtitle/map区間に限定し、ブリーフィングの別paletteを混ぜない。

11試験を通常Python／python -OでPASS。実記録validatorも通常／-Oで同一出力。

## 私的確認用ファイル

preview-02/title-0300.pngは全文表示の実capture。title-0120.png、title-0180.png、title-0390.pngは登場・残像・退場。title-preview.mp4は実212枚を2VSyncごとに取得して30fpsで並べた無音約7.07秒の参考動画。画像の消去加工、補間、合成frameなし。60VSync/秒という表示上の仮定で、実機時間や音楽同期の証明ではない。

本人追加要求の「ブリーフィング遷移からユニット表示まで、実音付き連続録画」は別単位で作業中。この無音clipをその納品と扱わない。

## ソース依存・公開範囲

run_preview.py、observe_native.lua、observe_entry.lua、render_preview.pyは既存native-map-overlay/publicの自作harnessから派生。差分はpreview_delta.patch、元/派生hashはDEPENDENCIES.json。preview_contract.pyは同階層private出力guard、check_runtime.pyは元native event契約に6-byte RAM例外だけを明示したもの。analyze_preview.py/test_preview.pyは今回の差分・画素・正常解放の検証。再現先はこのepisode-title/japanese-only-prototype階層、依存媒体とemulatorは既存private入力を再利用する。

公開候補は自作source・差分・数値/hash・報告のみ。原bytes、画像、動画、RAM、snapshot、媒体は含めない。全話、他入力経路、save/load、実機互換性の合格は主張しない。
