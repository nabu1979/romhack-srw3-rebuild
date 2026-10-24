# 原actorとHP受取先を分離するresolver（v20）

2026-10-24。固定v17を変更せずx86で残機能を実装。個体・武器の追加許可表ではなく、元のactor参照とHP recipientを別々に保持する。

## 実装範囲

`817EC`の直接linkと`95828..95878`のcommit解決に対応。初段は消費rowにbit4がなく、通常の正・非致死pairだけ。FFならoriginal、直接linkならそのactorをHP受取先とする。direct self-linkは原source通り自分を指し、偽のFF receiptを作らない。chain・cross-original・両side同一recipient・異actor同一raw・範囲外・withdrawn等は拒否。

- 原participants/actions/result indices・ordinary slot解決・資源ownerはoriginal側のまま。
- `Side[i]`だけresolved opponent actor/raw/HPを参照する。元commit・資源更新は変更しない。
- contextはoriginal actor/rawとresolved actor/raw、リンク解決、publication receiptをentry/tickで再検証する。Display既存invariantもresolved側を保持する。
- 新context認証に失敗したlinkを旧classifierへ渡して採用する経路はない。

## Gaugeに必要な最小master保護

元gauge `66794..667BC`は表示actorのrawからunit builder `B627C`を再呼出しする。HP/EN最大値はunit master `+24/+25`、`+22/+23`由来（`B65C8..DC`、`B692C..40`）。そこでlinked recipientに限りunit recordの固定format bounds／entry-relative加算を検証し、先頭0x30 bytesとrecord位置を保持する。武器slot0の所持は要求しない。builderが読む全装備・武器データの完全snapshotとは表現しない。

## 確認・未確認

- direct recipient／第三者alias／変更検出／master境界等のfocused42件、既存primary致死28・mitigation142を確認。
- bridge1TUの隔離build、旧1096対象不変。最初のbuildも保持し、master補強後は別名にした。
- 最終binaryの非link代表で元counter critical致死が生じ、両側数字root→pool/metadata復元→元commit1→MAP左右操作→exit0を確認した。入力時刻で元outcomeが変わるため、以前の別outcomeとの等価対照とはしない。
- **実direct-link入力は未取得。新link経路はsource/host確認まで**。hostの合成rowをゲームsaveに入れて成功例にしていない。通常UIの変形確認はactive formがno-linkだったためlink実証に数えない。
- 最初のbuildの試行はload後、master補強を優先して戦闘前に終了した。成功戦闘数へ繰り上げない。

次は元resolverのbit4分岐。calc recipientとcommit recipientの一致を別に確認し、一括で身代わり等と呼ばない。ARM更新は残機能確定後にまとめる。

## 後続の修正

[v21](../numeric-recipient-v21/README.md)で、link時のproducer/commit回復判定相手が異なる場合に備える非回復weapon source guardを追加した。v20の新link経路はこの方向proofが不足していたため、継続実装ではv21以降を使う。v20の非link実回帰と固定v17の対応範囲は取り消していない。
