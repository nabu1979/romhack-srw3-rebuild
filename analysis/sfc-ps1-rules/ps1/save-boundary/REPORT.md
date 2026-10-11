# セーブ・scenario state接続の代表的な固定範囲

2026-10-11。PS1単品SLPS-02530の固定hash EXEに対する静的検査。ゲーム・memory card・既存saveは変更していない。全save形式の復元や実行roundtripではない。

## 方式比較に効く結論

既存PS1表示/演出を残してSFC互換logicを接続する場合、計算用stateを増やすだけでは既存saveに自動保存されない。既存serializerには固定長copy、行ごとの詰め直し、checksum、live stateへ戻す副作用がある。既存方式を使うA/B案では、保存するstateの所有者と変換境界を決める必要がある。PS1上の別実装C案では、独自schemaを選べるが、PS1上のsave/loadとゲーム復帰を成立させる実装は別途必要になる。いずれも採用決定ではない。

## 1. scenario selectorとflagを含むstateのcopy

代表pack routine `8006C9C0` はbuffer `801C6000` の `0x1E80` bytesを初期消去し、次の固定copyを行う。

| 元のpointer slot | buffer内offset | copy長 | 根拠 |
|---|---:|---:|---|
| `8013BD3C` | `+208` | `10C` bytes | `8006CCD8..CD28`: 100h bytes loop + 3 word |
| `8013BD28` | `+5F8` | `4A0` bytes | `8006CAA4..CADC` |
| `8013BD34` | `+1008` | `D98` bytes | D90h loop + 共通8-byte tail、alignment別分岐あり |

**copy長の訂正（通常戦闘監視域の確認時）:** 旧版はD90h loopだけを全長として記録していた。CAF8側の非aligned loopとCB50側のaligned loopは、どちらもCB80..9Cの共通8-byte tailへ進むため、総長はD98h。[37命令gateと分岐・合流の根拠](../battle-handoff/observation-audit.json)を追加し、parser/evidenceも訂正した。初期raw pointer8019AC28と次state pointer8019B9C0の差にも一致する。10Ch state copy、flag/selector位置、checksum model、以前の自然save/load観測の結論は変わらない。

既存調査でscenario/block selectorとして確認した `(*8013BD3C)+12` は保存buffer `+21A`、flag68を含む `+A8` は `+2B0` に入る。代表unpack `8006C5A4` の `8006C5F0..C648` は読込みbuffer `801C0000+208` からlive stateへ同じ10Ch bytesを戻す。したがって、selectorやflag表現の変更はscenario VMだけで閉じず、この固定copyとも整合させる必要がある。

これはメニューの全save種別・全復帰シナリオを確認した意味ではない。保存handlerを呼び出すscript選択や実カードI/Oの成功は未検証。

## 2. 固定copy以外にも規則がある

同packはstate `+10A` 以降の74行・stride12hについて、対象rowのID/flag条件を見て末尾0を省き、行ごとにFFh区切りを付けてbuffer `+314` へ詰める。先頭10Ch bytesのcopyと、この行処理は別の処理である。未使用に見えるbyteへの任意追加や、record幅の変更がそのまま保存されるとは扱えない。

`80057F20` はchecksum領域 `+200` の4 halfwordを `0/FFFF/0/FFFF` にseedし、1E80h bytes全体の16-bit加算値とbyte XORを算出して、それぞれの反転値とともに書く。pack終了直前にはその4 halfwordをlive stateの先頭4 wordへ戻す。pack自体にもstate更新がある。

自作checksum modelは8 Python検査の一部として確認した。これは原CPUでのchecksum実行照合ではない。

## 3. memory card書込み入口まで

共通handler `8006C310` は `801C6000` を `8005791C` に渡す。後者は `bu%1d%1d:%s` のpathを作り、長さを保ったまま `8010B2B0` を呼ぶ。同stubはBIOS `B0/35` へ入る。固定sourceの[OpenBIOS B0 table](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/handlers.c)でも35hはwriteに対応する。これは承認済みRedux commit 9272f44が参照するsubmodule revisionの読取りによる裏付けで、新しいsoftwareの導入ではない。

bufferの最大初期消去長、実際に渡すwrite長、memory cardの割当block数は別物。代表handlerには1B80h/1E80hの分岐があるため、本調査を全save型の同一schemaとは解釈しない。

## 再現と制限

- `inspect_save_boundary.py /path/to/boot.exe --output evidence.json`
- `python test_save_boundary.py`
- 原EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`

80命令gateと、重要な6組のLUI＋符号付きmemory offsetを共通helperで計算した。全6組は隣接命令で途中のbase変更がない。別register・誤った期待addressは負対照で区別する。原命令CPU試験は追加していない。copy/詰め直し全体の実行照合、容量限界、例外復帰、カード上の既存save互換性は未確認。

## 後続の限定動的観測

[自然phaseのwriter trace](../phase-trace/REPORT.md)で、原ディスクのnew game→第1話操作→新規card save/load→操作復帰を確認した。save候補域は導入でもCPU copyに使われ、map遷移ではGPU DMAが801C0000..801CD3FFを横断した。この範囲内のgapを、既存契約のまま追加常駐RAMとみなせない。selectorは1のままで、別scenario切替・全phase寿命・既存save互換性は未確認。ここまでの静的証拠はそのまま保持し、動的観測と区別する。
