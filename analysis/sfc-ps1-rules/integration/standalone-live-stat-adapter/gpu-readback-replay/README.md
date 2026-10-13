# GPU読戻し対応後の連続起動検証

2026-10-13。結論は **前回GPU読戻し停止点を通過、固定1往復は未成立**。

## 確定した結果

- phase77の公式同commit＋読取専用getter buildを固定し、CH2の既知GPU→RAM枝だけを監視に追加。FIFO残長を同じ開始SWの前に2回読み、4-byte整列・要求長以下・全転送extentの境界と所有者を検査する。他の未対応転送は停止する。
- 自作host 312 cases（従来156を全保持）、通常/-O一致。runner Python 27、native observer 48 cases/4,134 checks、resource 5/214、v2 glue 41/444、実owner→glue結合18 checksを通過した。
- 最終ownerの実API install smokeは通常/-Oとも24 hooks/5 listeners、0 guest命令でRAM・register・PC/cycles不変。phase77のpre-SW停止fixtureと今回実行は別の根拠である。
- corrected prepared-02の連続coldbootで、frame11,876の旧停止点を通過。4読戻しのF/要求bytesは54,272/54,272、44,032/44,032が3件。全転送extentは予約832 bytesから外れ、carrier再利用可能時点だった。
- frame13,800、第5画像境界05-map-arrivalで完全画素一致が失敗し、その場で停止。最初の4境界は一致。台詞・顔・mapを含む矩形外全画素は一致し、差は右上x240..273/y0..21だけ264 pixels（500 bytes）。9つの既選択RAM範囲207,096 bytesは全byte一致した。
- 選択範囲の一致は全RAM/GPU状態一致の証明ではない。参照は区間ごとに新processでsnapshot継続、今回はcoldbootから連続。アニメ位相差には整合するが原因確定ではない。保存済み中間画像に今回と完全一致する標本はなかった。
- stable pause後の2 MiB RAM、GPR34、CP0x32、CH2を取得。保護820 filesと旧attempt証拠は不変。独立8,843 checksが通常/-Oで一致した。
- 戦闘算術、325/357、HP/EN/弾数writer、commit、最終mapは今回いずれも未到達。旧固定能力診断の成立をlive adapter成立へ流用しない。

## 失敗と修正の履歴

prepared-01はframe3,340で、検証側の既知ログ契約不具合を認めたため明示的に中断した。GPU preflight追加eventが従来のpending-DMA組を切断することを起動後に発見したもの。ゲーム側失敗ではなく、後続のunexpected_midrun_pauseは中断に伴う結果。元attemptとv1ソースを残した。

v2は同じCH2 register→preflight→admittedだけを1組として許し、欠落・重複・不一致を拒否する有限修正。ownerのaccess directionはevent種別との上書きを避けるaccess_kindへ変更した。この2修正以外に監視条件やゲームを緩めていない。v2停止は実際の画像gate不一致であり、v1の中断と混合しない。

## 再現用ソースと入力契約

このディレクトリは自作observer/runner/test/verifierと集約だけを保存する。元ROM/BIOS、媒体、RAM・register dump、スクリーンショット、生ログ、private URLは含めない。

実行当時の相対配置を維持して再現する。owner/*をprivate/phase78-owner-observer、runner/*をprivate/phase78-continuous-battle、review/verify_run.pyをprivate/phase78-independent-reviewへ置く。既存phase76 owner manifest/generator、native_observer.lua/resource_observer.luaと各testは変更せず再利用したため重複掲載しない。該当コードは[直前の単体起動観測](../native-gate/README.md)の保存形式と、原版入力からの自作生成手順を参照する。実際の旧phase76ファイル配置とsource hashはsource-manifest.jsonに記す。

生成manifestのpayload bytesと各run証拠はprivate作業領域の入力条件であり、この公開ソースだけで実ゲーム再現を完了できるとは主張しない。owner host testも生成manifestが必要。元版入力と既存manifestを用意した再現環境ではrun_host_tests.py、run_lua_tests.py、test_runner_v2.py、review/verify_run.pyを使用する。各ソースの固定hash・入力pathは当時の監査契約であり、移設時に黙って別入力へ差替えない。

DMA集約はcountとfirst/lastを保持し、中間全転送/linked-listのraw bytesは再構成できない。copy/source/clear/FIFO freshnessの細部は凍結ソース＋checkpoint/counter＋既存byte照合による根拠で、全raw traceではない。OS PID receiptは取得しておらず、単一Popen・排他launch marker・reset-vector起点・単調event・reload/resume禁止という連続性の根拠と区別する。

## 次の有限修正

今回停止結果を保全後、05-map-arrivalだけに限定し、既知9状態範囲の一致＋当該矩形外全画素一致を要求、矩形内差を全て記録する比較案が指示された。その他画像境界・owner・戦闘guardは維持する。新freezeで同じ1往復を再試行する計画であり、この記録の成功結果には含めない。任意差の自動許容、停止中TIM解析、全戦闘/実機保証へ拡張しない。
