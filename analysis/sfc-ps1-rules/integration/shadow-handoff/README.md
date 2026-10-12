# 計算結果からHP表示・1回確定へ渡すshadow契約

2026-10-12。既得の純計算fixtureを、**HPだけのhost内shadow状態機械**へ接続した。新しい原コード/ROM/RAM解析やゲーム実行はない。PS1のメモリへ書くadapter、flags encoder、消費/報酬処理は実装していない。

## 実装した最小単位

- `HPResult` は結果ID・左右の象徴的対象・開始HP・最終damage・flagsの版/出典を持つ。未確認の最終値、null、数値へのbool混入、別target、未知flagsを拒否する。
- 受け付けるSFC側は既得L8ライフルの4結果だけ。現在HP1500、damage650/325/1300/650と対応flagsを固定。各結果を2対象へ複製する人工配線テストであり、双方が同じ行動を取る合法な自然戦闘と主張しない。
- 原PS1の336/326は別の出典種別としてのみ受理する。SFCの期待値やflags変換には使わず、異なる出典種別を同じexchangeへ混ぜない。
- `Handoff` は不変のcommit用damage、未enqueue量、表示queue残量、表示HP、shadow HPを別に持つ。既得の自作enqueue/drain算術だけを使用し、各結果のN=1に限定する。
- 表示中はshadow HPを変えず、2対象の表示完了後に `commit_shadow` が一度だけ確定する。開始state/revision/台帳の一致を要求し、重複・古いstate・先行HP適用・未完了表示・順序逆転・payload差替えを拒否する。拒否時は状態不変。

このrevision/台帳は自作host契約の再適用防止用。PS1の既存save形式、RAM配置、実writerの採用案ではない。2対象を一度のhost操作で確定することも、原PS1が原子的transactionを持つという意味ではない。正常な公開APIを直列使用する1オブジェクトと引き継いだshadow台帳に限る。入力bindingは読取専用にしたが、Pythonの私有内部を書き換える操作を防ぐsecurity機構ではない。スレッド競合・crash recoveryや保存復帰までのexactly-once保証はない。

## 限定結果

|出典と条件|各対象damage|表示drain呼出数|shadow最終HP（左右）|
|---|---:|---|---|
|人工L8 通常|650 / 650|23 / 23|850 / 850|
|人工L8 防御|325 / 325|21 / 21|1175 / 1175|
|人工L8 熱血|1300 / 1300|26 / 26|200 / 200|
|人工L8 防御＋熱血|650 / 650|23 / 23|850 / 850|
|保存原PS1のHP投影|336 / 326|21 / 21|474 / 564（左開始800・右開始900）|

全て今回のhost計算。drain呼出数をframe・秒・実ゲーム速度へ換算しない。旧PS1の21/21という表示step観測との一致は、既得算術の再照合である。

+4に相当する未enqueue量が0になっても、shadow HPは未確定のまま。commit用damageは確定後も消さず、独立したcommit記録で二重適用を拒否する。これは[自然1交換](../../ps1/battle-handoff/REPORT.md)の「表示の後に実HP確定、+2は残る」という根拠に沿う自作防御契約であり、PS1実装の全経路保証ではない。

## 未確認を0で埋めない出口

`native_output()` は以下を未確認として**常に拒否**する。flagや消費量を0にして成功を返す経路はない。

1. SFC結果flagsからPS1 recordへの変換
2. live入力と盾等の最終特殊規則
3. 当否/critical・RNGの所有と呼出順
4. EN/弾数/SP/気力の消費
5. 経験値・資金・他unit/pilot更新
6. eventと変更stateのsave/load
7. PS1側writer・安全なstorage/呼出契約

[既存live adapter](../combat-boundary/live-adapter/REPORT_ja.md)はcore325/hit99と357/hit86まで。保存JSONのfinal damageと当否はnull、readyはfalseのまま維持する。これらをfinal resultとして渡す入力も拒否テストに含む。内部技術の未確認を本人に数値選択させない。

HP-only shadowの成功は、消費・報酬がないという判断ではない。その状態はそもそも模型に載せず、実出力を拒否することで境界を保持する。既存PS1 commitにHP以外の副作用があることを前提とし、HP専用APIとして呼ぶ実装には進めていない。

## テストと再現

```sh
python -B check_contract.py
python -B -m unittest -v test_handoff
python -B -O -m unittest -v test_handoff
```

33 testsを通常/最適化Pythonで確認した。[集約結果](results.json)、[検査記録](validation.json)。保存値・source hash・自作表示算術のAST一致を確認し、以前のpure fixtureだけをimportする。原ゲームのextractor、CPU interpreter、emulatorは実行しない。

`source-pins.json` は基準commit `6818f7f09d9cf2b4223ddcd40084c69405cbe6b7` の7出典を固定する。TIM解析や依存native skipの停止条件に変更はない。

## この後に必要なもの

実adapterの次工程は上の7領域について、選ぶ自然経路の入力・結果・副作用・writerを具体的に埋めること。現在の既得資料だけで自然出力を許可できる状態ではない。安全なnative配置や既存セーブへの追加台帳を今回選ばず、このhost契約の成立と自然接続未成立をここで分けて閉じる。

### 検査で修正した契約漏れ

初稿のqueueはdataclassの等価比較だけだったため650.0==650やFalse==0を受理した。canonical値を用いるためHP値は変わらなかったが、厳密型とpayload再検証を追加した。またconstructorにも右対象への攻撃→左対象への反撃という順序を固定し、公開bindingの差替えを拒否した。4負対照を追加して33 testsを再実行した。
