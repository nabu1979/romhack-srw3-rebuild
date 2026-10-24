# skip最終統合：effective weapon slot修正

2026-10-24。v25の機能範囲を保ち、元武器list位置とactionのeffective slotを混同していた共通resolverを修正する。歴史v10〜v25のsource／binaryは変更しない。

元 `B8288/B828C` はencoded high5をslotとして取り、`B8388..B839C` はeffective配列の20×slotへ進み、`B83A4` がweapon IDを保存する。従ってactionはlist indexではない。

修正版 `ordinary_slot.h` はbounded unit mount count全件を走査し、`encoded>>11 == action` が**exact1件**の場合だけ選ぶ。条件付きentryも重複判定から除外せず、曖昧なら拒否する。選択entryの`+2 & C0`は保守的に拒否。actionは0..31、list位置<countとは別に扱う。

選択4byte・list index・entry addressを既存unit/weapon/record identityへ追加し、context matches時にも全件を再走査する。別entryが同slotへ変化した場合や選択entryの未使用byte変更も拒否する。これによりlinked非回復guardが別武器sourceを読んでしまう可能性を防ぐ。元結果・guestデータ・Display・commitは変更しない。

## 必要確認

- O2 focused19確認：既知slot、list位置≠effective slot、beam sourceを含む重複・条件付き重複拒否、capture後別entry同slot化の拒否、選択4byte変異、slot31/32境界。
- host合成メモリのみ。実ゲームの武器list／flagを書換えた試験ではない。
- x86はbridge1TUを新出力へ再buildするrecipe。v24 Display header/objectは同一のまま再利用。ARM最終snapshotにもこの修正版headerを含める必要がある。
- **x86隔離build完了。** bridge1TUを再compileし、旧1335対象のhash不変を確認。最終x86で通常positive pairを1回実行し、元HP変化・2側数字root・pool/metadata復元・commit1・MAP方向操作・exit0を確認した。[集約](RUNTIME_SUMMARY.json)。これは新linked/回復の実入力成功や新しい○対照ではない。
- [v25機能と限界](../numeric-linked-feedback-v25/README.md) は継承。③のSFC棚卸しは停止したまま。
