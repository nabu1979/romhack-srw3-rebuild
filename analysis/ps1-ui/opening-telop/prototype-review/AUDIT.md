# 冒頭テロップ・最小runtime候補の独立監査

**PASS WITH LIMITS。** 固定SLPS-02530の新規開始テロップに限る6byte候補について、自然終端と既存skipの限定主張を支持する。未解決の修正要求はない。追加ゲーム実行、原入力の変更、外部サービスへの書込みはいずれも行っていない。

## 確認結果

- 入口bootstrapと5対の計11実行記録を再検査。記録済み542個のoutput hash、event連番、frame/tickの欠損と重複、終了条件を確認した。元disc・EXE・scenario・BIOS・emulator・2枚の元card・入口snapshotは監査前後で不変。10対照runの使い捨てcardも元cardと一致する。
- 独立に6個の符号付き相対branchを計算し、+5が既存opcode03へ着地し、待機0x3268へ戻ることを確認。原EXEの観測点と関連命令20箇所も照合した。最終RAMの該当scene windowは、原版が元window、候補が6byteだけ変更したwindowと一致する。
- 各A/Bの全0xA2C-byte visual-state、BGM専用6fields、音声以外のcommand列、記録されたBGM API引数列、03戻り地点のVM argument/depthとCPU SP/RAが一致した。
- 解除tickは自然5495、早期START95、中盤CIRCLE1865、CIRCLE保持95、終端近くSTART5365。候補の対象音声要求は全対照で0。原版の要求数は順に5、0、2、0、5。
- signal書込み/読取り、音声stop、opening task15解除は必要な順序と回数を満たす。解除後600frameの終端では全10runが同じ導入VM境界と画素hashに到達した。自然終端の画素はメモリ内だけで独立表示し、ブライトの最初の第1話導入会話を確認した。
- CIRCLE保持例では解除後405frameの入力保持を実際に観測した。全例で入力持越しが0という主張はしない。この例の最終入力はneutralで、最初の導入会話の画素は他の対照と一致した。

## 検証器とsource版

初期検証器にあったoutput hash未照合、解除回数の固定値、双方のframe/visual/case-return欠損、重複tick内BGM不一致の見逃しは修正された。最終版への独立メモリ内負対照8件を通常とPython -Oで再実行し、すべて拒否された。semantic負対照では変更したhashと連番もメモリ内で整え、深い完全性検査まで到達させた。元記録は変更していない。

bootstrap v0、自然対照v1、skip対照v2の各sourceは、run記録のhashと一致する。v1のcompleteはcapture前に記録されるが、自然2runはreturncode0・timeoutなし、最終pixels/RAMを含む全output hash一致、終了エラーログなしであり、修正対象のcapture失敗経路は発生していない。v2で自然対照を再実行したものとは扱わない。

最終runtime-validationはwriterを呼ばずメモリ内で再生成し、JSON正規化後に保存版と完全一致した。既存42 tests×通常/OのPASSログとhashも照合した。独立監査sourceの通常/O出力はbyte単位で一致する。

公開17ファイルのみの移設で、1件のtestが除外した中間JSONの存在を仮定する問題が見つかった。test所有の一時fixtureへ変更され、公開物の構成を変えずに再凍結された。監査側も現行公開sourceと必要な旧3sourceだけで版を照合する形にし、除外したv2重複archiveへの依存を除去した。更新後の公開17ファイルと読取専用原fixturesを使う移設先で、独立監査を通常/Oとも再実行し、元配置の最終数値と完全一致した。ゲームsourceと実観測は変更されていない。

## 限界

- 5495tickは同じ入口snapshotから復帰後の論理表示tick。入口snapshotは表示開始後2tick、最初の音声要求前に採取されている。
- visual-stateの一致は全画素の連続比較や全文目視ではない。VM stack全内容も採取していない。
- BGMのstate/command保持はPCMの同一性や、除外XA内に音楽が混在しないことの証明ではない。音源の試聴はしていない。
- 自然発火はclip1〜5。6番は静的・host検査だけで、自然実行の合格とはしない。
- 自然・中盤・終端近くの原版は候補より2Vsync遅い。CD activityとの相関を確認したが、原因説明は推定に留める。
- 入力試験は記録された4条件だけ。全時刻・全保持時間・第2pad・特殊入力・他場面・実機・早送りへ一般化しない。

## 凍結と再検査

試作の公開allowlist15件とmanifest2件、計17ファイルをhash・size・範囲で照合した。実際の個人path、原本、raw event、画面、音声、RAMは公開対象にない。過去の初期調査・初期監査の凍結manifestも再検証された。

監査の公開物はpublication_manifest.jsonで指定した最小5ファイルのみ。同一内容のaudit-optimized.jsonは公開対象から除く。

再検査: `python -B opening-telop/prototype-review/audit_review.py`。通常/Oの比較には、別の出力名を指定して同じcommandに`-O`を追加する。監査sourceはemulatorやwriterを起動しない。
