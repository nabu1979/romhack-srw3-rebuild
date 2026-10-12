# 世界情勢テロップ・保持中だけ早送りする独立runtime試作

## 結果

**PASS WITH LIMITS。** SLPS-02530の新規開始直後の世界情勢テロップだけを対象に、R1保持中は専用表示内部を最大2更新、解除後は1更新に戻すdebugger runtime試作を検証した。既存の6byteナレーション除外とSTART／○の全文skipを維持する。ROMパッチや常設MIPS hookはまだ作っていない。

固定PCSX-Redux `9272f4405b38affe1cf0a866691f43e628cb4a99` とOpenBIOSを使用。予定した8run／5比較のみを実施した。原disc／EXE／scenario／BIOS／元snapshot／使い捨てcard入力は各run前後にSHA-256不変。新規install、権限変更、他話調査はない。

## 仕様と入力の範囲

- 加速有効候補でも、無入力なら完全に通常進行。
- R1の実game保持maskは `0x0008`。一般的なpad bit表から推定せず、既設ReduxのR1操作とgame入力fieldを照合した。
- この場面の通常終端まで5,495更新すべてで、観測された副VM入力消費はthread15／opcode06／pressed-or-repeat mask `0x0820` だけだった。R1保持単独で既存skipは起きない。
- 既存START `0x0800`／○ `0x0020` を優先する。どちらかが押された更新は追加更新せず、既存skip成立後も加速を停止する。
- R1と他の全ボタン組合せ、第2pad、既存の直接task解除 `(held & 0x090F) == 0x090F` は今回の保証外。

## 狭い変更入口

前試作と同じ6個のscenario case-table低位byteだけをRAM変更し、音声case1〜6を既存の戻りopcodeへ向ける。適用操作の2 MiB RAM差分はこの6byteだけ。本文asset、音声共用handler、BGM資源、ROMファイルは変更しない。

早送りは、専用task15 callbackの内部更新終点 `0x800E9890` に置いたdebugger breakpointから、条件付きで `0x800E97FC` へPCを戻す。1callbackあたり追加は最大1回。

- 再入点はprologue／stack保存の後。visual pointerをa0へ、pad baseをv0へロードし直し、副VM loopのs0／s1も再初期化する。
- 再入点・終点とも分岐delay slotではない。RAは元callback stackに保存され、内部callのstackは復元済み。同一callback中のCPU SP一致も検査する。
- 副VM16本、local表示counter、palette等の内部進行を更新する。BGM／SPU／主VM／ゲーム全体clockは二重更新しない。
- `0x800E9904 → 0x800EE234` のrendererはcallbackごとに1回だけ。GPU ordering-table初期化／投入を二重に呼ばない。
- 各内部更新の終了でsignal fieldを確認し、非zeroなら追加更新をしない。signal1〜5もsignal7も次の主VM読取りまで残す。単一fieldに複数threadが書く仕組みをそのまま保持し、自然runでは書込み／読取りの列と論理位置が一致する。

これはinterpreter上のdebugger PC再入制御であり、実機用の設置可能なhookではない。

## 実行結果

callback数、内部論理更新数、Vsync数を分けて記録する。

| run | callback | 論理更新 | 解除Vsync |
|---|---:|---:|---:|
| baseline、R1保持 | 5,495 | 5,495 | 5,495 |
| 候補、無入力 | 5,495 | 5,495 | 5,495 |
| 候補、R1保持 | 2,763 | 5,495 | 2,905 |
| 候補、R1開始／解除2区間 | 4,896 | 5,495 | 4,896 |
| baseline、START競合 | 865 | 865 | 865 |
| 候補、START競合 | 754 | 1,412 | 865 |
| baseline、○競合 | 1,865 | 1,865 | 1,865 |
| 候補、○競合 | 1,754 | 3,412 | 1,865 |

保持はframe30から。toggleは300〜600、1800〜2100。STARTは800〜815、○は1800〜1815で、R1保持と重ねた。通常の初回callback間隔とVsyncは必ずしも1対1ではなく、保持候補は一部の追加処理がVsyncを跨ぐ。したがって最大2更新という仕様と実時間の約1.89倍は区別する。

通常／保持／toggleについて:

- **5,495件すべての論理visual-state（0xA2C bytes）が一致。** 加速中の中間更新も同じ描画前観測点で採取。
- 同じ論理更新におけるobject状態列と、副VM全threadの全opcode呼出し列が一致。object比較だけはrendererがshapeから転記するcache `+0x0C..+0x15` の10byteを除く。
- signal列は論理119/1559/2399/3059/4319で1/2/3/4/5、5495で7。省略、重複、上書きなし。
- toggleではR1保持・signalなしの599callbackが2更新、解除中4,296callbackが1更新。加速の持続latchはない。

START／○競合では、共通のskip前論理状態が一致し、成立後はどちらも64論理更新でsignal7となる。signal7書込み→主VM読取り→音声stop→0E000000 enqueue→A2/04のtask15解除→第1話導入を各1回確認した。

全runでopeningの音声enqueueは0、BGM controlはbank51／左右volume88、API引数列とcommand列は対照一致。BGMは実時間で流れるため、同じ本文位置での音楽再生位置は変わり得る。

解除後は600frame以上を観測。導入のVM待機位置とブライト最初の会話枠の画素hashは全runで一致。R1保持候補は解除予定frame5600まで待つため、比較画像の背景船だけが進み全画面hashは異なる。背景差を会話の飛越しと混同しない。

## 本文全ブロックの限定確認

内部状態列の一致だけを「全文画素を確認した」とは扱わない。別途、本文shape53〜57の各ブロックが通常と同じ順でrendererへ渡ることを確認し、次の保存画面で実際の本文ブロックを独立目視した。

| shape | capture Vsync | callback | 論理更新 | 全矩形 x,y,w,h |
|---|---:|---:|---:|---|
| 53 | 591 | 480 | 929 | 32,64,224,63 |
| 54 | 1,311 | 1,200 | 2,369 | 32,82,192,80 |
| 55 | 1,791 | 1,680 | 3,329 | 32,57,192,64 |
| 56 | 2,031 | 1,920 | 3,809 | 32,84,256,112 |
| 57 | 2,631 | 2,520 | 5,009 | 32,57,208,48 |

採取点 `EE318` はhidden flag判定後、primitive投入前である。ただしこの5例はflags=0、scale=4096/4096、幅<=256で、全矩形が320×232内。shape初期化 `EECD4` はIDと同時にgeometry cacheを設定する。原rendererの `EE350..EE3E8` はこの条件から通常SPRITEを組み立て `EEACC` を無条件に呼び、`EEB50/60` でordering tableへリンクする。保存画素の目視と併せ、5本文ブロックの画面内表示を限定確認した。

連続全frameのGPU最終出力、全glyphの正しさ、遮蔽や可読性を包括的に保証するものではない。raw画像・本文・描画データは公開しない。

## 再検証と公開範囲

- `python -B -m unittest discover -s . -p 'test_*.py' -v`
- 同じcommandの `python -B -O` 版
- `python -B verify_saved.py`

host testsは合成負例と最終公開数値だけを使用し、ROMや中間成果、private traceがなくても実行できる。`verify_saved.py` は公開allowlistのhash・source対応・保存結果の整合を検査する。私有runtime traceの再実行をしたという意味ではない。

私有入力を保持するrecovery配置での再実行は `run_probe.py --help` を参照。新しいlabelだけを作成できる。元snapshotを引数で渡し、既知固定入力と新たな使い捨てcardを使う。`analyze.py` は各source／output hashと全record coverageを検査、`finalize.py` は8run／5比較と代表本文geometryを再計算する。final結果の上書きは拒否する。

公開allowlistはsource、tests、説明、最終数値／hashのみ。私有raw、ROM／EXE／BIOS、save／snapshot／card、画像、本文、音声、asset、config、実行logは除外する。

## 常設化までの残作業

- MIPS hookの設計、コード配置／空き容量／分岐距離、registerとdelay-slot契約の実装。
- 常設化した実行物で同じ受入れを再実行し、他場面の音声／BGM／入力、ロード境界との統合回帰を行う。
- ナレーションXAの音楽・効果音混在や音響的なBGM保持を試聴確認する。
- 必要な実機／別emulator確認。全入力組合せや全話の動作保証は今回行っていない。
