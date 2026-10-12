# 武器改造除外境界の独立レビュー

2026-10-11。最終 consumer/routes 成果について、今回の限定静的調査として未解消の blocker はない。実装patchの安全性や自然実機動作を証明するものではない。

原EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。前後一致。原EXE・ROM・save・RAMは変更していない。自作の静的監査sourceと文書・検証記録を使用する。

## 指摘と最終確認

1. **出力先上書きの危険を修正済み。** 初版routes CLIはhash確認後に`write_text`し、原入力と同一の出力先やsymlinkを拒否していなかった。最終版は入力read前と書込み前の検査＋exclusive create。独立reviewでも自作sentinelのみを使い、同一入力・既存file・原入力を指すsymlink・dangling symlinkの拒否と内容保持を確認した。原EXEで破壊的な負対照は行っていない。
2. **table件数を限定済み。** weaponは1331 indexed entries、1330 unique records。ID0/1は同じ`8002D228`を指す。最大15800という通常stage走査の結果は変わらない。
3. **stage11条件の説明を限定済み。** `sp+18`は初期0で、`800B8374`に到達したgetter観測のみで更新される。`800B8334`が読むのはその最後の値。skipされた直前のraw entryのstageとは限らない。
4. **zero化の危険を正確化済み。** row全体や共有wordの無差別zero化と、正しく武器専用9byteだけを対象にする操作は異なる。後者が必ず機体fieldを破壊するという旧表現は修正された。どちらも本調査で実行・提案patch化していない。

## 独立に確かめた主要境界

- rawの`+7..+15`からeffectiveの`+6..+14`へ9byteをコピーするanchorは`800B6490 / 800B6498 / 800B649C`。getterはeffective+6を使い、偶数slotは上位nibble、奇数は下位nibble。
- 武器加算の合計は`800B85A0`でu16へ狭まり、0ならmutatorのstoreを省略。非zero引数の加算は65535で飽和。後段damage上限65000のanchorは別の`8007BBC0`。
- 合計65536が引数0となる負対照、65000超だが65535未満の値、65535到達/超過をhost modelで区別した。これらはPS1 CPU実行ではない。
- 原固定robot408件のlistには1280 entries、最大16 entries/row、最大slot17。flag80は0件、flag40は10件。この数値だけでcustom/runtime listや自然到達を判定していない。
- costの22byte strideとgainの20byte strideは別。type1の4000対誤stride90000を再確認。
- LUIとsigned ADDIU/load offsetの組合せを、unsigned合成の誤りと区別した。
- getter0や加算停止だけで、費用引落し・preview一時書込み・stage更新/同期・改造専用表示をすべて除外できるとはしていない。機体A9/06・07・08や共有currency/builderを保持する境界は両成果で一致。

## 検証結果

- consumer: 14 tests、通常/-Oとも合格
- routes: 14 tests、通常/-Oとも合格
- 独立review: 14 tests、通常/-Oとも合格
- 両evidenceを原入力からメモリ上で再生成し完全一致
- 両SHA256SUMSの全対象一致
- 最終source hashは`validation.json`に記録

再現: `SRW3_EXE=<owned exact boot.exe> python -B -m unittest -v test_review`。最適化版は`python -O -B`。

## 残す制限

- 全payloadのdirect J/JAL走査は、到達可能なcodeのみの解析でも、constructed pointer・overlay・別入力の不存在証明でもない。
- 原固定tableでflag80が0という結果から「stage11が完全にdormant」「この版では絶対に使われない」とは断定しない。
- 通常威力modelはstage0..10専用。stage11以上を拒否するのはmodelの検証範囲であり、原ゲームが同様に拒否するという意味ではない。
- routesの`replace_stage`は有効nibbleを書き換える人工保持model。任意の不正stageからの購入commit全体を忠実に再現する関数ではない。
- 原top-menuからの自然遷移、画面、cancel後状態、save/load、両軍を含む全経路は未実行。既存cleanupとreturn契約を同定しても、任意の位置からそこへredirectする安全性は未証明。
