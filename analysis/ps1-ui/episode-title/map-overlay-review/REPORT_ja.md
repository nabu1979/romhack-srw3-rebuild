# 第1話マップ上タイトル試作：独立監査

## 判定

限定範囲で合格。凍結済みの原版1回／候補1回を独立に再解析し、全面タイトル背景と専用音声commandの除去、マップ上のタイトル表示、既存配置・開始イベント・最初のマップsetupへの復帰を確認した。監査側ではゲームを起動せず、producer・原本・既存成果物を変更していない。

これは正規経路の同一snapshotからの8バイトRAM試作であり、ネイティブディスク版の完成・全話互換性・読みやすさの受入れを意味しない。

## 変更範囲と入力同一性

- EXE、disc、CUE、BIOS、emulator、snapshot、memory card、実行observer/runnerの現在hashを各armの実行前後記録と照合。一致した。
- 開始時の2 MiB RAMは両armともsnapshotから独立抽出したRAMと完全一致。
- 同じ1002Fの背景入口では、全RAMの差は指定の8バイトだけ。80010C77の3バイト、80010C7Cの1バイト、800A5C08の4バイトに限定される。
- observerを読み、唯一のRAM書込みAPIが上記patch loop内にあることを確認。PC/GPR・GPUへの直接書込みはない。音声JAL後のOR delay slot・epilogueは各RAM捕捉点で保存され、handler戻り値6001も両armで観測された。
- 背景入口のoverlay0/1無効条件、タイトル中の候補map bit0=1／overlay0/1=0を確認。帰還後の80/02/3F命令と全36slot clear consumerを保存し、後続4地点で全slot無効を確認した。

## 動作の一致

- 専用音声0D017001は原版1回、候補0回。それ以外14個のaudio commandと呼出元の順序は一致。共有queue、audio wait、signal処理はbyte比較と実行eventで照合した。可聴波形の検証ではない。
- タイトルjobの95個のunique node列、36回のenqueue、signal14→15→子cleanupの4→0→VM returnを維持。
- 生成16件＋既存9件のslot、unit ID、値、前値、VM引数PC、順序が一致。25回のJAL delay-slot storeを、直後のcallee 800A5C20でactual=valueとして別々に確認した。ログのkind上書き癖を考慮し、前値記録とcommit記録を二重計上していない。
- 開始イベント80010CC8→8001710F→80010CCDを維持。8019141C..8019C000の44,004バイトはイベント呼出・復帰・setup・停止で一致。イベント復帰時のframebufferも一致。
- 最初の84/00、引数PC80010D03、handler 8008881Cから1 VSync後に停止。controller override解除は固定hashのobserver内でsetup時・停止時とも確認した。独立したpad状態記録はない。84/00をハードウェア入力許可flagとは扱わない。

## 画面・palette・時間

両arm各8標本の画面列を独立に確認。元の文字出現・移動演出が候補でも進み、全文はマップ上に表示された。候補の+240F（1259F）と+270F（1289F）は明瞭な全文、+300F（1319F）はfade中だった。明瞭な2標本の間隔は30Fだが、その間の全フレームを確認したわけではなく、最初／最後の読取可能フレームは未確定。

signal14→15は原版84F／候補1F。signal14→root cleanup開始は84F／2F。signal14以前から全文が見えるため「可視時間2F」とは言えない。追加待ちは実装しておらず、十分な読取時間の受入れは残る。

map CLUT0..15の全256色・512バイトは各armの背景入口から全タイトル標本・後続地点まで不変。両armも同じ意味の捕捉点同士で一致し、実RAMとpalette捕捉の対応も確認した。絶対フレーム番号だけで異なる進行段階を比較していない。実map page状態は1D/1C（4bpp、x=832/768 words、y=256）。drawenv初期値のpage0を実map描画pageとは扱っていない。

## 同一ではないもの

原版／候補のtitle returnは1501F／1364F、イベント復帰3232F／3072F、停止3244F／3084F。最終CPU PCは同じだがcycle数は異なり、setup GPRではa0が13011／12851。最終全RAMは13,705バイト、27個の4 KiB pageで異なる。これらをすべてtimerや描画scratchと断定せず、同一性は検証したcode、意味状態、scenario/state/unit pool、paletteに限定する。

## 検証物

独立audit code、27試験（正例1・負例26）、evidence、validation、hash manifestを公開用に収録。通常Pythonと-Oの双方27/27合格、audit出力も完全一致。欠落音声対照・map bit false・stale overlay・配置欠落・event return欠落・停止位置違い・範囲外patchなどを拒否した。

原版bytes、snapshot、RAM、画面、標本contact sheetはprivate側のみ。公開用は自己作成code、hash、限定されたdecoded facts。本監査は全話、skip/cancel、save/load、実機、native portの検証を追加していない。
