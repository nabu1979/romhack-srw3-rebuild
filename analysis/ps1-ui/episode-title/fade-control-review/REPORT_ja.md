# 短い3フェードの独立監査

結論：最初の1話・一度の記録済みcoldbootに限りPASS。監査による追加エミュレータ起動、媒体変更はない。

## 確認結果

- 3つのVM引数だけを対象にした5命令・20バイト領域の一時RAM patch。実際に異なるアドレスは10バイト。46/47/46の呼出しは3/2/3回で、8回すべて原handler復帰時に元命令を復元。7つのRAM境界でも元命令を確認。
- patch/restore合計44 word write、176 byte write、実差80 byte operation。従来の英語sprite非表示6バイトを含む合計write operationは182バイト。ディスクEXE変更やPC/GPR操作はない。
- flags bit0が表示ON/OFF、bit13がderived palette選択であり、別物。yield時は表示ON・derived palette選択OFF。46の既存phase 0→1→2と返値、47の完了phase 2／返値を確認。
- 日本語を含む他のsprite定義、95 title job node、36 enqueue、180 update hold（初回179と後続179回減算）、signal／cleanup順、25配置と実store、音command・BGM呼出し順、通常event復帰を参照runと独立照合。
- 4つのtitle後境界で0x8019A218..0x8019BFFFの7656バイトが一致。全RAMは825〜964バイト異なり、全RAM／全pixel同値は主張しない。
- 入口15F、title復帰30F、event呼出し45F前進。ただしevent復帰12272F、最終12284Fは参照runと同じ。動画全体が45F短縮とは言えない。

## 検査自体の強化と負対照

最初に読んだ静的modelはPython assertに依存し、-Oで検査が消える問題があった。producerが明示例外へ変更し、既知の原EXE全体hash gateも追加した後の最終版を、通常／-Oの両方で再監査。結果とmodel生成JSONは一致した。元命令、EXE hash、read/write範囲、不正REGIMM branch、命令上限の6負対照に加え、係数0、following46再構築省略、display無効化の3意味論負対照を実施。独立runtime検査も通常／-Oでbyte一致し、restore欠落・phase誤り・hold短縮・配置誤りを拒否した。

最初のassert版をファイル保存する前にproducerの変更が完了していたため、その版のhashは未保存。最初の保存modelは明示例外化済み・EXE hash gate追加前。最終modelは別hashで記録した。静的modelの修正はcoldboot実行中のobserver／runnerを変えておらず、実行前・実行後・最終保存版のhash一致を確認した。

## 限界

- paletteの終端一致は同一sourceが条件。45Fの時間差によるmap色cycling差は許容される。
- abort時の復元はコードレビューのみ。意図的runtime faultの注入試験はしていない。
- 音の検査はcommand／dispatch順。実PCM／動画は別資料の監査対象で、ここでは試聴やsample単位同期を主張しない。
- 全話、skip/cancel、save/load、実機、永続媒体patchの採用判断は対象外。

再実行可能な自作検査：audit_model.py、audit_runtime.py。入力は引数で受け取り、public結果には原binary、raw trace、assets、private pathを含めない。
