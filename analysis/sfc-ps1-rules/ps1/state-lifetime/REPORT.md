# PS1 state/buffer寿命: 同じ領域を使う代表境界

## 判定

**main初期化・state reset・save pack/loadで同じnamed範囲へ到達する静的証拠を確認した。既存契約を変えず、その範囲を空きRAMとみなす追加常駐案は不合格。** 配置変更や特定phase後の再利用が理論上不可能という意味ではなく、その可否は未証明のまま。A/B方式の選定や本体改造はしていない。

対象はSLPS-02530、EXE SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。全数値・span hash・file offsetは [evidence.json](evidence.json)。すべて終端を含まない範囲。

## 同じnamed範囲への接続

| 用途 | 初期配置と代表範囲 | 同じ範囲へ到達する処理 |
|---|---|---|
| scenario | `[8013BD40]=8019141C`。block64の論理12,664 bytesを置く場合は `8019141C..80194594` | main初期化clearに包含。loader `800B21A8..B8`が同pointerを使用 |
| unit rows | `[8013BD28]=8019A218`、`8019A218..8019A6B8`（4A0h bytes） | main初期化clear、reset `800C71A0`のclear/74行sentinel設定、pack `8006CAA4..CADC`のcopy元 |
| state head | `[8013BD3C]=8019B9C0`、`8019B9C0..8019BACC`（10Ch bytes） | main初期化clear、pack `8006CCD8..CD28`のcopy元、unpack `8006C5F0..C648`のcopy先 |
| state rows | `state+10A`、`8019BACA..8019BFFE`（534h bytes） | main初期化clear、C0/00 `800C3038`の再clear、packの74行×12hの読取り対象 |
| save input | `801C0000..801C1B80` または `801C0000..801C1E80` | load入口 `8006C278`のclear、続くread引数。同buffer `+208..+314`をunpackがstate headへcopy |
| save output | `801C6000..801C7E80`（1E80h bytes） | pack `8006CA34`のclear、その後`+208..+314`へstate headをcopy |

main初期化clearは **8019141C..801C0000、191,460 bytes**。entry側のBSS相当clear 137,984 bytesとは別の処理・別範囲である。main初期化clearにunit/state等が包含されることを独立算術でも検査した。save inputはちょうどその終端から始まり、交差は0 bytes。

state headとrowsは **8019BACA..8019BACCの2 bytesを共有**する。これはsource範囲の重なりを述べたもので、ゲームの不具合とは判定しない。二つを独立した未使用領域として予約できない。さらにpack後の`8006CE18..CE3C`はchecksum由来halfwordをstate先頭4 wordsへ書くので、packをlive stateに全く触らない処理として扱えない。

## 固定値と寿命を混同しない

- pointer slotの値は原EXEの**初期値**。全writer・間接aliasを探索しておらず、全gameで不変とはしていない。
- reset/save routineがあることと、特定のゲーム進行でそれらがこの順序で実行されることは別。今回は関数内の処理境界を接続し、実phaseの時系列到達性は未確認。
- scenario代表長は論理block長で、全buffer容量・sector丸め後の一時I/O長ではない。最長scenarioにも拡張しない。
- `801C1E80..801C6000`の16,768 bytesは今回の二つのsave bufferと交差しないが、他consumer・overlay・寿命が未確認。空きRAMとは認定しない。
- 確認したclear範囲へ追加常駐させるなら、既存clear/read/writeとの両立を設計する必要がある。ロード時期を変える案やphase限定再利用は、その設計・観測なしに合格にしない。

## 次に必要な観測は1本

**使い捨ての検証snapshot上で、代表scenario切替とsave/load往復を含む1本のtraceを取り、上記named範囲と3つのpointer slotのwriter PC・操作境界時刻・値の変更を記録する。** 目的は再利用候補が必要期間中にclear/上書きされるかを絞ること。alloc/free全探索・全scenario・全game high-waterには広げない。1本のtraceでアクセスが見えなくても、直ちに全phaseの空きRAMとはしない。

## 再現・安全性

このfolderでPython 3標準libraryのみを使用する。

```sh
python inspect_state_lifetime.py BOOT.EXE 3_SCE.BIN --output replay.json
python validate_state_lifetime.py BOOT.EXE 3_SCE.BIN --evidence evidence.json --output validation-replay.json
python -m unittest test_effective_address.py test_state_lifetime.py
```

14 span gates、16組のLUI effective addressと10組の領域交差を独立算術で照合。EA helperはbase register一致・途中clobber・signed offsetを検査する。constant構築もregisterと符号を検査し、JAL delay slotの定数完成はcalleeへ入る前の限定例として扱う。汎用dataflow emulatorではない。

出力は原入力と同一path・symlink・hardlinkなら書込み前に拒否する。ガードの負対照は自作dummy fileだけで実施し、原EXE・archive・saveでは試さない。入力不変を確認後、別fileへatomic出力する。24 tests、2入力のin-memory改変拒否、通常実行と`-O`での再計算を通過した。[validation.json](validation.json)

公開物は自作source、hash/offset/数値JSONと本報告のみ。原EXE/archive/save、dump、decompile、runtime log、私的pathは含まない。ゲーム/BIOS実行・memory cardアクセスはしていない。

## 後続の限定動的観測

[自然phaseのwriter trace](../phase-trace/REPORT.md)で、原ディスクのnew game→第1話操作→新規card save/load→操作復帰を確認した。save候補域は導入でもCPU copyに使われ、map遷移ではGPU DMAが801C0000..801CD3FFを横断した。この範囲内のgapを、既存契約のまま追加常駐RAMとみなせない。selectorは1のままで、別scenario切替・全phase寿命・既存save互換性は未確認。ここまでの静的証拠はそのまま保持し、動的観測と区別する。

後続traceのunpack PC 8006C8E8では、666回のbyte writeのbounding min/maxが8019BACA..8019C261となった。本資料の0x534は固定clearと比較用hash sliceの長さで、state全体の終端ではない。このmin/maxの間を連続に全て書いたとも、全stateサイズを同定したとも扱わない。
