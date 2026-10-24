# プロローグ R1 早送り：現行速度の約3倍

既存UI CHDのBOOT callback全416bytesが旧native-fastforward自作コードと
一致することを実データで確認した。現在のR1は最大2内部更新/callback。
今回の変更は最大6更新（従来早送りの3倍、通常の最大6倍）にする。
signal・終了処理・入力次第で追加更新を止めるため、全編の実時間が厳密に
3分の1になるとの保証ではない。端末・emulator実動作は未確認。

`patch.py` は固定元BOOTを受け取り、新しいbytesを返すだけ。
元CHDやファイルは書き換えない。変更は既存自作callback内6words/17bytes。
隣接関数、本文、ナレーションredirect、BGM制御、通常速度、START/○全文skip
は変更しない。本文が速く進むためBGMとの相対進行位置は変わり得る。

## 有限budgetと保存契約

s2を6で初期化。VM処理後3callの旧NOP delay slotで、順にs0をthreadcount
xor16へ、s2を1減算、s1をbudget枯渇判定へ使う。前2calleeは実BOOT上leafで
s0/s1/s2非変更、最後のcalleeは保存復元する。次の判定はcount不一致または
budget枯渇をsignalにORする。R1、START/○、既知script PCの条件は旧まま。
s0/s1は次更新のVM入口で再初期化され、s2含む全保存registerはreturnで復元。
rendererは1callbackに1回。追加RAM/永続状態/領域拡張なし。

## 最小確認

`FOCUSED_RESULT.json` は現BOOT一致・変更範囲・callee保存契約と、既存独立
MIPS-Iモデルによる16代表条件の結果。モデルはload/branch delayを実行し、
calleeのcaller-savedを破壊して保存register/stack復帰を検査する。
R1で6更新、通常1、signal停止、skip優先、stale thread拒否、palette両buffer、
再適用拒否を確認。実ゲーム実行や聴音の代用とはしない。

supportには既存repo `native-fastforward/build_hook.py`（名前は
`prologue_build_hook.py`）、`native-fastforward-review/audit_callback.py`、
同`mips_model.py`の無変更copyを置く。

```sh
python -B test_patch.py --support /private/path/to/unchanged-support
```
