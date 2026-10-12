# 反復fade短縮候補の連続動画・実音監査

## 結論

完成した第1話RAM候補動画54.93秒を再読込みし、実音54.92秒との対応を確認した。全1,643枚の実captureと1枚の末尾保持画像を検査し、映像PTSと記録PCM offsetの差は全件0秒。AAC復号音と同一実行の実PCMの相関は0.998814で、3つの途中区間にも実音がある。音楽差替え・内部cut・補間frameはない。

採取画像の完全黒は冒頭の読込区間1件だけになった。9580–9960F、次の通常画像9962Fという端点は前版と同じ。新動画では9.67–16.06秒、6.39秒で、前動画6.37秒との違いはPCM出力時刻による。長黒をカットして短く見せたものではない。最初のpatch以前の561枚は前版の生画素とbyte一致した。

日本語「第1話／暗雲」の位置・字体と宇宙mapは実captureで確認した。毎2VSync採取なので、未採取の奇数frameまで黒の不存在を証明するものではない。短fadeのhandler・palette・配置・event・状態検査は[実装側](../fade-control/REPORT_ja.md)および[独立監査](../fade-control-review/REPORT_ja.md)を参照。

## 再現

既存の[実音監査コード](../japanese-title-audio-review/audit_audio_video.py)と[暗転測定コード](../fade-timing/measure_dark_intervals.py)をSHA-256で固定し、自作audit_fade_delivery.pyから使用した。通常Pythonと最適化Pythonの結果はbyte一致。映像・音声・生画像・RAM・私的パスは本成果に含めない。

    python audit_fade_delivery.py WORKBENCH OWNED_FRESH_PRIVATE_OUTPUT

動画SHA-256: 5d9cb4c30302ff0f25e71dd181529f25ae4d97d142fd0b40d5ce9367cc0a9885

動画size: 7,458,790 bytes。映像960×696、音声AAC stereo 44,100Hz。復号末尾の812sample paddingを含み、実PCMとの比較は共通長で行った。音出力clock上の同期であり、内部mixer遅延・sample-exactなgame event・主観的聴感を保証しない。

この監査は既存の完成記録を読むだけで、新たなゲーム実行は0回。候補はRAMにのみ適用され、媒体常設・他話適用は未完了。監査後に本人が短fade改善の見た目を了承し、次に読込み待ちの改善検討を指定した。
