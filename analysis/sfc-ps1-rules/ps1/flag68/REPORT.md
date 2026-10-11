# 改造上限flag68: VM命令境界を一段確認

## 結果

PS1単品SLPS-02530の改造menuは、state `+A8 bit08` が0なら5段、1なら10段にする。今回、**自作scriptを原VMで実行してflag68の書込みを確認**し、実scenario archiveの候補1か所を単なるbyte一致から「entryから辿れる命令境界」へ進めた。

後続の[entry選択元の追跡](../flag68-entry/REPORT.md)で、selector64とblock64読込を前提にした局所callerと原E8 handler6caseを確認した。以下の命令境界証拠と組み合わせるが、全startup経路の証明ではない。

物語上の解禁時点はまだ未確定。block64を「第64話」と呼ばず、entry2が何のeventとして選ばれるかも別の確認事項として残す。

## 1. 同じbitへ接続する経路

- VM `80069AAC`: current opcodeは `8013BF7C`、引数pointerは `8013BF78`。table `8011DC08` からhandlerへdispatch。
- opcode D0 → `800B9E28`、subopcode 00 → `800B9E6C`。
- subhandlerは後続little-endian u16を `800BA49C` へ渡し、`6003`を返す。
- setter: state pointer `8013BD3C`、byte offset `A0+(index>>3)`、mask `1 << (7-(index&7))`。index68は `+A8 bit08`。
- `800697F8` のgetterはboolでなくmask値を返す。flag68では0か8。
- 改造menu `800A6398–800A63B0` は同じbyte/maskを参照して5/10を `gp+24F` に保存する。ここは静的確認であり、menu操作を実行した試験ではない。

VMのreturn上位nibble6は引数数を進めて次opcodeへ、Dは進めたあとyieldする。0なら同じopcodeを待つ場合がある。単純な全opcode固定長の推測decoderではない。

## 2. scenario候補の境界

hash固定された `THIRD/3_SCE.BIN` のarchive block64はfile `98DD0`開始。自己相対entry2は `99C65`（block内 `E95`）。ここから17命令の限定walkで `99C99`（`EC9`）の D0/00/68へ到達する。entryから52bytes先。

歩いた範囲のopcodeはA1、60、00、A0、A6、01、02、A5、0A、D0。各subhandlerの返す引数advanceと元MIPS return命令を確認した。graphics/audio待機のyield/retryはあるが、この局所列のcommand handlerにflag68を条件として迂回するbranchは見つからない。

[inspect_boundaries.py](inspect_boundaries.py) はこの小範囲だけをdecodeする。未知opcodeを長さ1として読み飛ばさず失敗する。原EXE/scenario hashと選択return命令をgateする。結果は [boundary-evidence.json](boundary-evidence.json)。原script全文は含めない。

限界:
- entry2を選ぶcaller、block64を選ぶゲーム進行条件、scenario名は未確認。
- 指定範囲の命令境界は、実ゲームでそのentryが選ばれることや待機が解除されることを証明しない。
- block1のもう1か所は従来どおりbyte候補のまま。block64の結果を自動で外挿しない。
- script後段や別entryでflagがclearされる可能性の全探索は未実施。

## 3. 原VMの限定実行

[VM fixture](../../integration/ps1-flag68-runtime/README.md) で6/6一致。自作の D0/00/index16 とyield命令を、元interpreter・dispatcher・setter・getterで実行した。flag67/68/69、既存0/FF/A5/08のbit保持、次script PC、next opcode、counter、他255bytes不変を確認。

原payloadは一切patchせず、追加領域に自作bootstrapと短い人工scriptを置いた。実scenarioを起動した結果ではない。市販BIOS・実ゲームentryは使用していない。

この証拠は「flag68と5/10段menuのbitは一致する」を強めるが、「どの話で10段が開くか」の答えにはまだしない。
