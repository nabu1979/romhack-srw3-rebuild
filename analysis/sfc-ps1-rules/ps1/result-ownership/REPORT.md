# 戦闘結果・実HP確定・表示消費の局所所有契約

追記: 後続の[通常戦闘1回](../battle-handoff/REPORT.md)で自然なenqueueと実HP確定まで観測した。この文書自身の局所/静的検査と、その追加結果の範囲は分ける。

2026-10-11。SLPS-02530の提供EXEから限定した原byte sliceを私有の自作fixtureへコピーし、既存PCSX-Redux interpreter / OpenBIOSで実行した。ゲーム原本、save、discを変更・実行していない。

## 結論

計算済みdamage `D=30` をraw HP100へ適用する原commit sliceは、1回で70、同じ結果を再適用すると40になる。SFC側でHP70を確定済みの状態を模して、初期raw HPを70にして同commitを呼ぶ場合も40となった。`result+2` はcommit後も30のままであり、局所commit自身は一度だけ適用する保護を持たない。

独立した表示descriptorに表示前HP100と自作の残量30を与え、原表示更新sliceだけを動かすと表示HP70・残量0となり、raw HP70は変わらなかった。残量が0になった後の反復も無変化だった。

したがって、この通常・非撃墜・非吸収の局所経路では、実HPの確定をSFC側と既存PS1 commitの両方へ任せてはいけない。一方、表示descriptorとraw stateを分離し、正しい表示残量を与える契約なら、今回の表示sliceはraw HPを再適用しない。

これは方式B全体のhandoff合格ではない。通常の `result+4` から表示残量へenqueueするゲーム本来の経路は未同定・未実行で、今回も必須未確認として残る。

## 1. 何がどこへ書くか

- 結果保存：`80095758..80095760` が同じDをresult `+4` と `+2` にhalfword保存。fixtureの結果recordは `8013C110`
- 実HP確定：`8009598C..800959AC` で `+2` を読み負差分を作り、`80095A34..80095A68` で `*8013BD34 + rawIndex×0x1E + 0x16` に加算する。fixtureではraw tableを `801D0000`、indexを0とした
- 表示消費：`800D0C50..800D0CE8` が残量 `80157428 = 80156CB8+0x770` を `max(残量>>2,1)` ずつ消費し、A1で渡したdescriptorの `+0x0E` を更新。今回はA1=`8015D948`、最大HP=`+0x10`、raw tableとは別領域
- 確認済みの `+4` 消去：吸収consumer leaf `800DBC5C..800DBCF4` はflag `0x0400` と状態byteを条件に、`+4` を表示残量へ加えて0にする。状態byteはFFとなる。同leafを直後に反復しても重複enqueueしなかった。`+2` は30を保つ

`+4` の通常結果scriptによる参照は前報で静的に確認したが、そのscriptや通常enqueueを今回実行したわけではない。通常6入力の表示残量は自作ハーネスがDで直接初期化した。これを原enqueueの実証と混同しない。

## 2. 7入力のCPU実行結果

当否計算後を模した `D=30 / D=0` の結果消費である。命中判定、damage式、SFC engineは実行していない。各行が1つの入力ケース。

| 入力 | D | 初期raw HP | 原commit回数 | commit後raw HP | 初期表示HP→消費後表示HP | 表示消費後raw HP |
|---|---:|---:|---:|---:|---|---:|
| PS1で1回確定 | 30 | 100 | 1 | 70 | 100→70 | 70 |
| D=0で1回確定 | 0 | 100 | 1 | 100 | 100→100 | 100 |
| 同じcommitを反復 | 30 | 100 | 2 | 40 | 100→70 | 40 |
| SFC確定後を模してPS1でも確定 | 30 | 70 | 1 | 40 | 100→70 | 40 |
| SFC確定後を模して表示だけ消費 | 30 | 70 | 0 | 70 | 100→70 | 70 |
| D=0、表示だけ消費 | 0 | 100 | 0 | 100 | 100→100 | 100 |
| 吸収のenqueue/消去leaf | 30 | 100 | 0 | 100 | 70→100 | 100 |

通常D=30の最初の表示stepは100→93、残量30→23。吸収では70→77、残量30→23。いずれもraw HPはその直前の値を保った。

各入力では最初の表示step、続く32step、さらに残量消費後の4stepを観測した。37step×7入力=259回の表示slice呼出しであり、CPUケース数は7。全体では5種類のsliceを計278回呼ぶ。生成/消費field、before/after、選んだ隣接guardを含む175値が予測と一致した。guardは選んだ位置の検査で、全RAM書込み監視ではない。

## 3. 原byteと切り出し条件

5範囲、計396原byteを元のRAM addressへ無変更コピーした。移設・branch書換えはない。ゼロ初期化した自作PS-X EXEにその範囲と自作ハーネスだけを入れ、原EXE全payloadは入れていない。

最初の4範囲の終了addressに自作 `JR RA / NOP` を置き、範囲外の処理へ進ませない。吸収consumerは元のreturnまで含むleaf。元のcall/calleeはこれらのslice内にない。分岐先はコピー範囲、自作return、または明示した別sliceへ接続することを検査した。

結果readerのactionは0で、`800959A4` の分岐を取らない。delay slotの負差分計算はそのまま実行する。撃墜・通常commitの吸収判定・支援unit解決・EN/気力等の副作用は、このcommit切出しの外に置いた。

表示sliceのstoreは、残量への1箇所とdescriptor `+0x0E` への4箇所だけ。callee callはない。原byteを独立decodeしたwrite setと、別のraw tableを持つfixtureのbefore/afterが、今回のraw HP不変を支える。誤って表示descriptorとraw stateをaliasさせるadapterまで安全にする証拠ではない。

重要EAも再照合した。raw pointer slot=`8013BD34`、表示base=`80156CB8`、消去先=`8013C114`。符号付きoffsetとbase registerを検査している。

## 4. 方式Bへ渡す必要条件

1. 実HP更新の所有者を一つにする。SFC側が最終HPを確定するなら同じ結果へ既存HP commitを再適用しない。PS1側へ確定を任せるなら、SFC側は同じHP差分を先に書かない
2. `result+2` は使っただけでは消えない。周辺schedulerが1回だけ実HPへ適用する契約が必要
3. raw HPの確定後でも、表示descriptorには表示前HPを用意し、正しい残量で表示後HPへ進める。descriptorの独立性を保つ
4. `+2`、`+4`、表示残量は同一fieldではない。確認済みの吸収経路では `+4` の消去と状態byteがenqueue反復を防ぐ
5. 既存handler全体を単に飛ばすと、今回切出し外のEN・撃墜・気力・flags等も落ち得る。各副作用の所有者を別途決める必要がある

今回の終了点は「二重適用が起きる局所条件」と「独立descriptorに対する表示更新sliceのraw HP不変」の実証。通常enqueue実経路、全戦闘種別、全表示/演出、PRNG契約、save整合、PS1実機動作・RAM/timingは未完了であり、採用方式の確定には使わない。

## 再現

既導入のRedux/OpenBIOSと、指定SHAの合法な原EXEを用いる。生成物・実行記録は公開しない新しい作業directoryへ作る。

```text
python build_probe.py /path/to/boot.exe /path/to/fresh-output
python run_probe.py --redux-root /path/to/redux --workdir /path/to/fresh-output
python verify_probe.py /path/to/boot.exe /path/to/fresh-output /path/to/analysis-output
python test_output_guards.py
```

公開sourceから新しい作業directoryへ再生成・再実行し、fixture・manifest・観測JSONが初回とbyte単位で一致した。同じ7入力の再現であり、異なる14ケースではない。2回とも原EXE SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7` は不変。

入力と生成先がpath、symlink、hardlinkで同じfileになる場合は生成前に拒否する。3つの生成先それぞれのaliasと出力同士のhardlink、計10負対照をdummy入力で確認した。

公開物はsource、slice範囲/hash、数値観測、検証JSON、本報告のみ。原EXE/data/font、396byteの生dump、派生fixture、save、私有pathは含めない。
