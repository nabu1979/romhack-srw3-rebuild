# SLPS-02530: PS1実装方式のための容量・メモリ代表調査

## 結論

**PS1上で動くことを必須とするA/B/C比較用の静的証拠。安全な追加常駐領域はまだ確定できない。**
EXEロード終端からRAM上端までの単純差は784 KiBだが、初期化領域、heap設定、既存buffer、stackがある。ディスク容量やゼロ列を追加RAMとして数えない。A/B/Cの採否はこの調査だけでは決めない。本体改造・新規software導入・ゲーム実行はしていない。

対象EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。
数値と根拠spanのhash/offsetは [memory-layout-evidence.json](memory-layout-evidence.json)。範囲はすべて終端を含まない。

## RAMの実測ではない、静的配置証拠

- **ロード**: EXEは1,230,848 bytes、うちpayloadは1,228,800 bytes = 1,200 KiB。`80010000..8013C000`へロード、entryは`80054274`。
- **初期clear**: headerのBSS/memfill欄は0。しかしentryは`8013BE70..8015D970`を4-byteずつclearする。137,984 bytes = 134.75 KiBのBSS相当領域で、payload末尾400 bytesと重なる。リンカ由来のsection名までは確定しない。
- **stack**: EXE headerは`801FFFF0`、SYSTEM.CNFは`801FFF00`。さらにstartup自身がtable `80054324`の値`00200000`からSP=`80200000`を設定する。この値はRAM終端境界で、stackは下方へ使う。headerの値だけで予算を決められない。最大深度・割込み余裕は未測定。
- **heap初期化引数**: `80054300`からA0(39)へ、start=`8015D974`、size=`0009A690`（632,464 bytes）を渡す。size式は`200000 - [80124408]（値8000） - 15D970`。JAL delay slotがstartへ4を加えるため引数上の終端は`801F8004`となる。これは呼出し引数の算術値で、allocator内部境界・free量・stack衝突の証明ではない。
- **別clear**: mainの`80068924..38`は`8019141C..801C0000`の191,460 bytesをA0(2B)でclearする。この領域は上記名目heapの中にある。両者を別々の空き領域として加算できない。

終端計算では`lui ...,8016`とsigned immediate `D970`を加え、`8015D970`となることを生成・回帰検査で確認した。

## CD読込み先の代表例と旧証拠の訂正

EXE data `8013BD40`（file `12C540`）の初期値は`8019141C`。`800B21A8..AC`はこのslotを読み、file ID14のarchive loaderへ渡す。`80058FE8`は引数を`80058724`へ転送し、CD側分岐では同じdestinationをread setup `80100C10`へ渡す。I/O state・header cache・分岐条件が必要で、実I/O完了は未確認。

代表block64はfile `98DD0..9BF48`、logical size 12,664 bytes。CD側分岐の要求sector数は`ceil((0x5D0+0x3178)/0x800)=7`。2048-byte sector modeかつpointerが初期値のままなら、一時read範囲は14,336 bytes、`8019141C..80194C1C`となる。論理block長と一時read長を区別する。別引数`801D0000`の役割・容量はここでは確定しない。

以前の「`800DFAB4`が`[8013BD40]=800D45C4`を初期化する」という結び付けは成立しない。局所7命令は次の通り。

```
800DFA9C  lui   a0,0x8016
800DFAA0  lui   v1,0x8014
800DFAA4  lw    v1,-17092(v1)
800DFAA8  lui   v0,0x800D
800DFAAC  lw    v1,28(v1)
800DFAB0  addiu v0,v0,17860
800DFAB4  sw    v0,-17088(a0)
```

a0は途中で変更されず、実store先は**8015BD40**、値は800D45C4。scenario slot 8013BD40とは別であり、800D45C4をscenarioの確定bufferとして扱わない。この別pointerの役割・lifetimeは未同定。読み込み後の全writer/aliasの探索はしていない。

## ディスクと本体制約

- 既存のhash検証済みinventoryではraw image 579,191,760 bytes、246,255 × 2352-byte sector。data track 232,605 frames、audio track 13,650 frames。CHD圧縮後347,355,189 bytes。これらは保存形式の容量であり、常駐RAMや安全な追記可能量ではない。
- 本体main RAMは2 MiB。VRAM 1 MiB、SPU RAM 512 KiBは別用途で、RAM mirrorも容量を増やさない。[SonyのPS one一次発表・p.2](https://www.appelsiini.net/keitai-l/ps/PS1_press_release.pdf)、[psx-spx Memory Map](https://psx-spx.consoledev.net/memorymap/)
- headerとBIOS名の解釈は [EXE形式](https://psx-spx.consoledev.net/cdromfileformats/#cdrom-file-playstation-exe-and-systemcnf)、[BIOS allocation](https://psx-spx.consoledev.net/kernelbios/#bios-memory-allocation) に照合。psx-spxはcommunityの一次研究資料で、Sony公式資料とは区別する。[sources.json](sources.json)

## A/B/Cへの含意と次の判定条件

- **A 既存処理の個別変更**: 小変更なら追加常駐量を抑える方向を取り得るが、helper/state追加には明示的な領域所有権とlifetimeが必要。既存ゼロ列への配置の安全性は未確認。
- **B 既存表示演出 + SFC互換logic**: 新logicと既存表示・scenario・CD bufferの同時使用量、二重state、橋渡しbufferを予算化する必要がある。名目heap約618 KiBを丸ごと追加engineに割り当てられる根拠はない。
- **C PS1上の別実装**: 既存配置に縛られない構成を設計できる一方、同じ2 MiB制約の中で描画・音声・CD・scenario・save・入力を成立させる実装/検証が要る。PCのみでの動作は達成条件にならない。

共通の未確認は、phaseごとのlive-setとoverlay再利用、alloc/free全経路、stack high-water、描画/音声/展開のpeak、CD待ちとsave/loadを跨ぐbuffer所有権。次に候補を狭めるなら、起動・マップ・戦闘・intermission・loadを代表phaseとして、確定した領域に対するwrite/alloc/stack観測を行う。今回の終了点は制約・未確認の整理であり、その実行観測には進んでいない。

## 再現・検証・公開範囲

Python 3標準libraryのみ。ローカル所持の入力を引数に渡し、版違いはhashで拒否する。disc inventoryには既存公開版を使用する。

```sh
python inspect_memory_layout.py BOOT.EXE SYSTEM.CNF 3_SCE.BIN disc-inventory.json --output replay.json
python validate_memory_layout.py BOOT.EXE SYSTEM.CNF 3_SCE.BIN disc-inventory.json --evidence memory-layout-evidence.json --output validation-replay.json
python -m unittest test_effective_address.py
```

自作EA helperはLUIからload/storeまでの**欠落のない局所命令列**を受け、signed offset、base register一致、途中clobberを検査する。branch/call/trap・未知命令は保守的に棄却し、一般的なdataflow解析には使わない。13テストは8016/8014+BD40、positive offset、境界値、別base、load/addiu/register-move/LUI clobber、制御分岐の負対照を含む。

[validation.json](validation.json) は10 span gates、再計算一致、決定性、4入力の改変拒否、入力hash不変を確認。ゲーム/BIOS/実機試験ではない。公開物は自作source、短い報告、hash・住所・数値JSONのみ。原EXE/archive、dump、decompile、runtime log、私的pathは含めない。

## 後続の限定動的観測

[自然phaseのwriter trace](../phase-trace/REPORT.md)で、原ディスクのnew game→第1話操作→新規card save/load→操作復帰を確認した。save候補域は導入でもCPU copyに使われ、map遷移ではGPU DMAが801C0000..801CD3FFを横断した。この範囲内のgapを、既存契約のまま追加常駐RAMとみなせない。selectorは1のままで、別scenario切替・全phase寿命・既存save互換性は未確認。ここまでの静的証拠はそのまま保持し、動的観測と区別する。
