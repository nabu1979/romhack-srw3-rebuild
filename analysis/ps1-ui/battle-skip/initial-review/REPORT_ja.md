# □決定候補: 独立review

## 判定

**最終判定: PASS（限定scope）。** producer最終manifest SHA256は `497652b973a27469c402a3451218f6cf33aef9aa5e742b2b2bacffeefa41f839`、明示allowlistは12files。

保存済みの最初の敵攻撃に対する「反撃開始」行、menu 11 / row 0 / choice 0、identity controller mappingでの短い□単押しについて、既存actionの競合を観測しなかったという結論を支持する。player側の最終攻撃prompt、他行・他menu、長押し、同時押し、別mapping、global操作全般へは拡張しない。

演出skip自体の実装可否は未判定。入力候補の成立と、安全な演出cleanupへの接続は別の判断である。

## 独立に確認した事実

- 固定PCSX-Redux commit `9272f4405b38affe1cf0a866691f43e628cb4a99` の `src/core/pad.cc` を再取得。blob `948f11f170811a3ab79fdc2c7c349d19aa25e7dc`、□=15・○=13、packet byte順、active-low overrideを確認。原EXEと保存RAMの28個の別実装instruction gates、16-entry identity mapping、VM signed16分岐とも整合した。
- 2runは同じ原snapshot/card、同一AppRun・observerからの保存観測。復元直後RAMは原battle23のfinal RAMともbyte一致。observerのstateをRAMから独立に読み直し、両runの初期・終端値と一致した。
- 各runでprompt entry/returnをframe 0–119に各120回、Vsync frame 120で正常終了。無入力のVM戻りは全120回0。□はframe 30でpress、32でrelease、raw/mapped edge/heldは30で0080、31でheldだけ0080、32で0。VMは5006→5007→D002、次frameには同じ80011D56へ戻る。
- `button_filter_return` のbreakpoint 8006B7D0はdelay slot前なのでv0=7。後続のVM帰還時に5007となる。この2つを混同していない。
- 監視した計算result store、実HP store、reset入口等18地点は各0回。write通知0、保留after-store0、終端point countsは実event数と一致。producer入口8009510C自体は監視しておらず、その入口への到達回数を直接測ったとは扱わない。
- 最終画素hashと監視stateは一致。全2MiB RAMの差は8015D6E7と8015D707の2byteのみで、各無入力36 / □30。原pad処理のraw/mapped bit7 repeat counterに対応する。全RAM同一という主張にはしていない。
- 原CUE/BIN/BIOS/snapshot/cards、既存runtime、EXEと52個のprivate観測fileを照合。読取り前後不変。reviewでは新規ゲーム実行、install、patch、repo/GitHub書込をしていない。

通常1交換の既存記録も再読した。battle24で336/326生成、battle26/29で表示残量+4が消費され、battle31で+2に基づくraw HP900→564 / 800→474の確定が各1回。途中の8001385E callはmap復帰側8001388Dを含むため、その全体を描画だけとして省略する承認はできない。原計算・原commitの単一所有者を維持する候補方針は妥当だが、EN・弾数・気力・報酬・event・RNG・音声・resource cleanup・撃墜や特殊効果は今回未検証。

## 検証器の修正と観測への影響

初回凍結版では、終端frame/writes/pending/counts、restore frame、□のVM戻り/mask、sample欠落の8種の破損をproducer validatorが受理したため、修正を依頼した。これは検証器のfail-closed性の欠陥であり、保存済み生trace・RAM・画像hashの結論に反証はなかった。出典のlocal pathと、監視していないproducer入口の表現も修正対象とした。

修正後、同じ実eventの8改変はすべて拒否された。出典path/hashと、監視result storeに限定した表現も確認した。producerは通常/-O各22 methods（42負対照variants）、独立host testsは各9 methods（17負対照variants）合格。static inspector・probe summarizer・独立auditのCLIは通常/-Oとも再生成しbyte一致した。

最終凍結hash・再試験数・修正後の負対照結果は `validation.json`、生観測の独立照合は `review-evidence.json` に記録した。公開候補は付属 `publication_manifest.json` の明示allowlistのみであり、ディレクトリ全体を公開してはいけない。

## 再検査

Python 3標準libraryのみ。以下のBASEは原private資料を保持するrecovery root。入力directoryへのcache作成を避けるため-Bを付ける。

    python -B -m unittest discover -s BASE/battle-skip/initial-review -p 'test_*.py' -v
    python -B -O -m unittest discover -s BASE/battle-skip/initial-review -p 'test_*.py' -v
    python -B BASE/battle-skip/initial-review/review_initial.py BASE --producer-manifest-sha256 FROZEN_HASH

独立host testsは9 methods、17負対照variants、合成fixtureを使用。producer側の65536入力はbyte-swap modelの全入力検査であり、65536個の原CPU実行fixtureではない。reviewの新規CPU fixtureとゲーム実行はともに0。

工具source: [PCSX-Redux pad.cc](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pad.cc)。このreviewは原ROM・code列・画像・会話・音声・生snapshotを公開候補に含めない。
