# 軽減・取消分類を共通表示へ接続（v19）

2026-10-24。v17固定成果を保持したx86残実装。原結果を変更せず、表示用の論理分類だけを既存consumerへ渡す。

## 実装

- class00の半減分類 `182/183/186/187` は正値だけでなくhit-zeroにも、`18A/18B/18E/18F` は致死にも対応する。元半減後のclamp/lethal判定を尊重し、再半減しない。primary致死なら従来どおりcounterのHP impactだけを抑制し、元資源処理は残す。
- class00の取消分類 `80/81/84/85`、`100/101/104/105` はdamage0を必須に、既存no-impact表示maskへ接続。critical bitが残る取消を一般missの許可拡大にしない。
- raw flags/result16byte、計算receipt、slot/recipient/非alias・no-link・no-substitute・表示復元・元commitの契約は不変更。未知class10/40等、guard分類との未確認組合せは拒否する。

元`955BC..955C8`はdamage0とhit bitの消去を行い、criticalは残し得る。元MAP feedback `97614..97620`はhitなしなら`979B0`へ進み、hit-effect enqueueを飛ばす。80/100専用例外はない。これは元の長い戦闘演出全体が通常missと同じという主張ではない。半減後は`956C8..95754`の通常clamp/lethal処理へ進む。

## 確認と残限界

focused分類・raw結果変異・zero/lethal・primary抑止境界と既存境界を確認し、bridge1TUのみを隔離buildした。型推論のcompileエラーはunsigned明示で修正してからbuild、旧1029対象は不変。

実ゲームの1代表では通常致死が発生し、既存撤退台詞→単側数字root→pool/metadata復元→元commit1→MAP左右操作→exit0を確認。新しい半減致死はこの試行では発生していない。半減正値の通常対照は[v18](../numeric-half-damage-v18/README.md)の証拠を再利用し、今回の半減zero/致死と取消80/100はsource/host確認までと区別する。成立するまでRNGを回す試験はしない。

外部capture helperは接続できなかったが本体は正常継続した。新数字画像の目視証拠には数えない。ゲーム入力・save・raw状態はprivateだけに保持する。

次はlinkの実HP recipientと原資源所有者を分離する。全戦闘・全campaign・全端末完了は未主張。ARM更新は残機能確定後にまとめる。
