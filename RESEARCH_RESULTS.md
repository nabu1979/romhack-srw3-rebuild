# 研究結果の索引

現在の採用範囲は[現行仕様](requirements/CURRENT_SCOPE.md)、利用版は[v1.2](README.md)です。本書は作業順ではなく、知りたい結果から根拠・source・再現手順へ進む入口です。

## 完成版の実装を調べる

| 論点 | 結論・入口 |
|---|---|
| F方式の戦闘処理 | [v1.2実装](analysis/ps1-ui/battle-skip/f-style-unification/README.md)。第3次の準備順は元からFと一致。数字182B・ゲージ162Bの原scriptも一致し、MISS・0ダメージ経路・paletteを調整。同期signalと原結果確定を維持。 |
| 原計算と表示の分離 | [CHD実装](analysis/ps1-ui/battle-skip/chd-native-resumption/README.md)／[移植手順](analysis/ps1-ui/battle-skip/chd-native-resumption/PORTING_PROCEDURE.md)。MAP結果script全体にはHP確定があるため丸ごと呼ばず、表示だけを借用して二重確定を避ける。[元MAP境界](analysis/linux-native/ps1-map-weapon-flow-20261020/REPORT.md)。 |
| メモリ・描画資源 | [v1.2](analysis/ps1-ui/battle-skip/f-style-unification/README.md)のstate配置・task pool・metadata所有期間と復元。未対応分類は原経路へ戻す。30公開hookは維持。 |
| MAP開始索引 | [v1.1の実装と再現](analysis/ps1-ui/episode-title/index-cache-repeat/README.md)。世代・VM文脈・発行箇所・完了frameを照合。実行モデルのheader回数と実CD読込回数を区別。 |
| 音楽再利用 | [raw chunkの契約](analysis/ps1-ui/expanded-ram-cache/music-chunk-cache-native/README.md)。成功した読込だけ保持し、元lowRAMへ戻す。SDK/SPUのpointerと寿命は変更しない。 |
| 画像処理 | [原経路への復帰](analysis/ps1-ui/expanded-ram-cache/image-bypass-diagnostic/README.md)。load/draw・normalizer計9patchを外した媒体が旧完成版の基盤。 |
| プロローグ | [最大6内部更新](analysis/ps1-ui/opening-telop/chd-six-update/README.md)。R1保持／解除と既存全文skipを維持。 |
| タイトル・会話枠 | [タイトル統合](analysis/ps1-ui/episode-title/native-title-cache-integration/REPORT_ja.md)／[会話枠統合](analysis/ps1-ui/integrated/opening-frames/REPORT_ja.md)。代表場面の状態・表示照合と、全場面未検証を区別。 |
| カイ・起動CRC | [精神1項目](analysis/ps1-ui/kai-spirit/README.md)／[起動監査](analysis/ps1-ui/startup-crc/STARTUP_AUDIT.md)。原ゲームの起動待ち削除ではない。 |

## 失敗・不採用から残す知見

### 画像・音楽resident

同曲readyの要求省略、同bufferでの画像表示は原作に既にあるため、毎回CD読込という前提は誤りです。画像builderは入力を上書き正規化するため、加工済みbufferの再投入やpointer差替えだけでは不十分です。音楽もSPU容量・SDKのsource保持・close寿命が別に残ります。

画像・音楽共有residentの配布後に無音／会話停止等が報告され、局所修正モデルでは実症状の解消を証明できませんでした。現行は音楽をraw chunk→元lowRAMへ戻す方式にし、画像は原経路へ戻しています。画像の限定モデル一致でも端末上の遅延・誤表示は再現せず、GPU/DMAや非同期処理を含まないモデルの限界が残ります。正確な単一故障原因を確定したものではありません。

[原I/O境界と方式比較](analysis/ps1-ui/expanded-ram-cache/BATTLE_IO_REVIEW.md)／[音楽切分け](analysis/ps1-ui/expanded-ram-cache/music-bypass-diagnostic/README.md)／[画像切分けと採用結果](analysis/ps1-ui/expanded-ram-cache/image-bypass-diagnostic/README.md)。

### 戦闘スキップの所有権

固定BOOT外のシナリオscriptを一律に拒否すると、正規のE8呼出し／E7復帰や共有後処理まで止めます。一方、未知RAM全体を正本扱いにはできません。固定入口、有限のstack効果、epoch/root、native frameを追跡し、計算・分岐・確定の境界で固定根拠を再取得する設計を採りました。

通常D0 predicateと唯一のskip判定の区別、撤退callbackの自軍／敵軍深さ、移動後の確認caller、pool/metadata復元も必要です。[bindingの実装群](analysis/linux-native/ps1-native-binding-v7/README.md)／[撤退・後続戦闘](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/README.md)／[Androidの移動後攻撃](public/android-baseline/MOVED_ATTACK_V8.md)。

試験のexit0だけで操作復帰を合格にせず、busy/frozen記録を保持します。入力時刻による通常／skipの結果差、後選択比較、表示scratch差、退役機ammo再構成差も詳細証拠に残しています。一般の全RAM/RNG同等性へ拡張しません。

### SFC戦闘・育成の移植（中止）

[両版比較](analysis/sfc-ps1-rules/REPORT.md)では成長・地形・命中／damage・改造が異なり、能力値の置換だけでは移植できません。固定GM／ハヤトの1往復では325／357のnative計算・資源・MAP復帰を確認しましたが、汎用移植ではありません。[固定診断](analysis/sfc-ps1-rules/integration/gm-native-diagnostic/README.md)。

[保存再開試験](analysis/sfc-ps1-rules/integration/gm-one-exchange-save-load/README.md)はその後に原PS1処理で追加1交戦した条件です。[live能力adapter](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/observer-diagnosis-stop/README.md)はnative計算・確定まで未到達で、観測Lua例外をゲーム故障と断定していません。現在版はPS1の戦闘・育成を維持します。

## 過去の測定を再確認する

- [索引cache A/B](analysis/ps1-ui/episode-title/index-cache-review/FINAL_REVIEW_ja.md)：対象区間377→329 VSync、CD要求14→11。全演出や実機の短縮率ではありません。
- [初期host依存skip試作](analysis/ps1-ui/battle-skip/square-input-prototype/REPORT_ja.md)：代表反撃往復で通常2,379／skip986 VSync、8回の乱数呼出列と主要状態を照合。全RAM31,263B差と将来seed差あり。現行CHDの測定値ではありません。
- [旧再配置の停止地点](analysis/ps1-ui/battle-skip/native-build/shifted-runtime/REPORT_ja.md)：最初のMAP前の未確定読取で停止。後に成立した8 MiB CHDと混同しません。
- [初期テロップ](analysis/ps1-ui/opening-telop/native-fastforward/README.md)：元416B callback・全5,495論理更新の表示順と終端。初期2内部更新と現在6内部更新を区別。
- [タイトル統合比較](analysis/ps1-ui/episode-title/native-title-cache-integration/REPORT_ja.md)：代表自然起動の1,603画像、主要状態7,656B、配置25件、展開12件277,353B。全RAM・音声波形同値ではありません。
- [連続映像の補正](analysis/ps1-ui/episode-title/recording-correction/README.md)：全VSync記録。実機やsample単位の音声同値証明ではありません。
- [解析工具・媒体検証](validation/ps1-tools/INDEX.md)：SLPS-02530／01727／01924の識別、内部整合、Ghidra・Redux/OpenBIOS。外部既知良品一致とは別です。
- [Android／PortMaster](RESEARCH_RUNTIMES.md)：x86、ARM64/QEMU、本人端末の証拠を分離。

## 再現資料の扱い

source・recipe・検証JSONの元パスは維持しています。自作sourceだけでなく、指定hashの本人所有媒体・私有抽出物が必要です。v1.2配布source ZIPは実装commit時点の再現依存126fileで、repo全履歴ではありません。原素材・BIOS・saveをGitへ追加しません。

進捗の日誌はGit履歴に残し、現行の読み口からは分離しました。過去版の限定成功・失敗・未確認は各技術報告を正本とし、今回の整理で試験結果を変更していません。
