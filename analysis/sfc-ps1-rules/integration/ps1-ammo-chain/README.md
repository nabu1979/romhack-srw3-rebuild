# PS1の3武器: 弾数field・資源検査・減算

2026-10-13。SLPS-02530の原EXEをread-onlyで限定確認。
ゲーム起動・CPU実行・本体変更はない。停止中の画像parser／配置／native skipには依存しない。

## 固定データから消費まで

| 武器 | PS1 ID | source+0C 基本弾数 | 武器slot | 装備group | 弾数map |
|---|---:|---:|---:|---:|---:|
| ビームサーベル | 1 | 0 | 0 | 0 | 255、管理先なし |
| ビームライフル | 2 | 10 | 1 | 1 | 0 |
| バルカン | 3 | 5 | 2 | 2 | 1 |

この3件の基本弾数は[SFCの対応武器](../sfc-resource-chain/README.md)と一致する。
管理先を決めるのは基本弾数0という値ではなく、機体の装備entry側のgroupである。
PS1装備wordは武器IDを下位11bit、武器slotを上位5bitに持つ。
第三byteの下位6bitがgroup。今回3件は条件bitがなく、group0/1/2からmap255/0/1が得られる。

### 容量と管理先

- `$800B8718–$800B872C` はsourceの8-bit countを
  `(old_halfword & 0x801F) | (count<<5)` としてeffective武器+8へ格納する。
  格納先の予約fieldはbits5..14だが、このsource byteが供給するのはbits5..12。
  readerは `(halfword>>5)&0x3FF` を用いる。最大弾数を一律1023や255と断定しない。
- `$800B81A4` のbuilderは出力map18byteを255で初期化し、受理した非0groupに
  `group-1` を対応武器slotへ記録する。
- 現在弾数は `*0x8013BD3C + 266 + 18*unit_index + mapped_index` のbyte。
  武器slotとmapped_indexを混同しない。LUIの符号付きoffsetも独立照合した。
- builder入力unit引数のbit80が有効な場合に容量から現在弾数を初期化する。
  `$8007CC54` のmap取得呼出しが常に弾数を補充するわけではない。
- 別の `$80079F0C` には18slotの管理対象だけ容量をbyte保存する経路がある。
  今回はこの局所storeを確認しただけで、全補充・シナリオ初期化の順は追っていない。

### 使用検査は部分的な根拠

`$8008C9A0–$8008CA64` に到達した場合、mapが255以外かつ現在弾数0なら
effective武器flagsのbit1000と理由bit1を立てる。
現在ENが武器EN消費をunsigned比較で下回る場合もbit1000と理由bit2を立てる。
先行条件による不許可bitは、この資源sliceで消さない。

前段のmode分岐・資格・気力等、後段の射程・対象判定は別である。
今回のresource_gateが通っても `full_weapon_usable` はnullのままとする。

### 減算helperと戦闘側の呼び方

`$80079FC4–$8007A0CC` はmap255を除き弾数byteを1減らす。
**helper内には現在0の防止がなく、人工入力0は255へwrapする。**
SFC helperの0維持とは異なるが、資源検査を経た正常ゲームで弾数0から実行できるという主張ではない。

同helperは武器引数のbit80がなければENもu16で減らす。
bit80はENのstoreだけを抑止し、弾数減算は抑止しない。
既知commitの `$80095A94` はdelay slot `$80095A98` で武器引数にbit80を付ける。
直前の局所条件はFB/FC/FDをこのcallから除外する。他の全到達条件は未証明。

[既存EN調査](../ps1-en-chain/README.md)では同じcommitの後段にdescriptor由来の
EN減算があることを確認済み。したがってこのcallを通常の「弾数＋ENを減らす関数」として
置換すると、ENの二重消費を起こし得る。今回独立監査が新たに確認したのはbit80抑止までで、
後段ENの根拠は前成果に依拠する。

## SFC/PS1比較とHP-only契約への判定

| 項目 | SFCの限定経路 | PS1の限定経路 |
|---|---|---|
| 基本弾数 | 0 / 10 / 5 | 0 / 10 / 5 |
| 管理先 | 装備word group8迂回、group0/1 | 別group byte0未管理、1/2→map0/1 |
| 現在255 | 初期値読出しのsentinel | 今回helperでは普通のcount、1減算で254 |
| 現在0の減算 | 保存せず維持 | byte wrapで255 |
| EN不足の減算 | 0へ飽和 | u16 wrap。戦闘callではhelper ENを抑止 |

**HP-only契約へ自然な資源commitを追加できる段階ではない。**
既存[shadow契約](../shadow-handoff/README.md)のstateはHP・revision・適用台帳だけで、
資源・actor/slot・行動成立条件を持たない。自作sourceをAST確認し、既存の消費未確認blockを維持した。
`contract-assessment.json` は次を明示する。

- 今回の局所算術を使う独立した人工resource projectionは構成できる。
- native出力またはHPと統合したresource commitの解禁はできない。
- 必要なのは自然actor/slotと現在資源、全SFC cost／行動規則、miss/cancelを含む成立条件と
  一回消費の境界、既存PS1 writerとの所有分担。SP・気力・flags・event/save等も未解決。
- 未確認値を0で埋めず、既存HP-only sourceもnative_outputの拒否も変更しない。

同じ弾数数値が判明したことと、状態更新を安全に統合できることを分けて閉じる。
次の有限候補は、既得の代表通常戦闘で消費するactor/slot・弾数・ENの前後値と
writer回数を結び付けること。その実観測は今回行っていない。

## 再現・監査

正本SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。
原EXEのhash/layoutと7個の既存自作source pinを検査。59個の命令gate、9範囲hash、
3武器の選択scalarを保存した。独立監査ではbranch/load delay、符号offset、pointer連鎖も確認。
新規26 host testsを通常／`-O`で実行。原CPU実行との照合ではない。

```sh
python -B -m unittest discover -s analysis/sfc-ps1-rules/integration/ps1-ammo-chain -v
python -O -B -m unittest discover -s analysis/sfc-ps1-rules/integration/ps1-ammo-chain -v
python -B analysis/sfc-ps1-rules/integration/ps1-ammo-chain/ammo_chain.py \
  --exe /path/to/owned-exact-source.exe --output /new/path/evidence.json
```

原データ、全命令listing、RAM dump、セーブ、私的URLは含めない。
元ファイルと本人セーブは変更していない。全経路・全武器・全戦闘の完成判定には使わない。
