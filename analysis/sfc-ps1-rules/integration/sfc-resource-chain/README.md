# SFCの先頭3武器: 弾数初期値・使用判定・消費の限定連鎖

2026-10-13。原SFCの固定表と関連する小さい命令範囲をread-onlyで確認した。
PS1の意味を当てはめず、SFC側のproducer・consumer・減算から対応を取った。
ゲーム起動・原CPU実行・本体変更・自然戦闘の再観測は行っていない。

## 確定した対応

| SFC武器 | ID | 装備word | 弾数group | record+7 初期弾数 | record+8 基本EN消費 |
|---|---:|---:|---:|---:|---:|
| ビームサーベル | 52 | 0x2034 | 8、今回の弾数経路を迂回 | 0 | 0 |
| ビームライフル | 56 | 0x0038 | 0 | 10 | 0 |
| バルカン | 362 | 0x056a | 1 | 5 | 0 |

名前・IDは既存[対応資料](../amuro-weapon-fields/README.md)を継承。
3番目はバルカンであり、バズーカではない。record+9の別閾値も3件とも0。
今回の命令ではそれをunit byte `$1607+index` と比較する。気力という既存ラベルや
UI表記自体を新しく画面照合したわけではない。

### 弾数は武器IDだけで決まらない

- `$00979A` の選択準備はrecord+6/+7をwordとして `$7F7C60+slot*2` に複写。
  +7が同wordの高byteに入る。
- 装備wordの `(word>>10)&15` が弾数group。0〜7だけが弾数を管理し、8以上はこの経路を迂回する。
- `$0098B7` の8個のoffsetは `0,1,128,129,256,257,384,385`。
  現在弾数は `$1B06+unit_index+offset[group]` のbyte。
  したがってガンダムのライフル／バルカンは隣接byteだが、どちらのword更新も隣を保持する。
- `$00A632–$00A63E` の初期化尾部は8個の弾数byteを255にする。
  選択処理は現在0を拒否、255ならrecord+7で遅延初期化する。
  続くEN・閾値検査や、さらに後段の射程・対象判定は別である。
- `$02DE86–$02DED3` は該当groupの現在弾数を1減らす。0は減らさず、255なら
  record+7を読み、その値が非0なら1減らして保存する。

**0の意味を一律に「無限弾」としない。** サーベルはgroup8だから弾数処理を迂回する。
人工負対照では、group0・初期弾数0・現在255の選択時は0を書いたあと再検査せず進む。
同条件の消費helperは書かず255を残す。元の局所挙動をそのままfixtureに残し、改善していない。

### ENは別field・別減算

- 選択準備はrecord+8/+9を `$7F7C80+slot*2` に複写する。
  +8が非0なら現在EN byte `$1786+unit_index` と比較して不足を拒否する。
- `$009C7E–$009C83` は同wordを `$0EDC` へ準備。
  通常／反撃の準備 `$02D154/$02D1A0` はlow byteを `$0E98/$0E99` へ **TSBでOR** する。
  加算ではない。通常準備の `$02D120` は両byteを先に0にする。
- `$02D1F1–$02D1FC` と `$02D246–$02D251` は8-bitでENを減算し、underflowは0へ丸める。
  最大EN等に使われる隣接byteはそのbyte storeでは変わらない。
- `$02D53C–$02D57E` には別のbit20による20追加、255飽和がある。
  `$0E85` のbit20はcounter側costへ先に反映。`$0E85&0x8F!=0` ならそこでreturnし、
  残る場合だけ `$0E87` のbit20をprimary側costへ反映する。
  このflagのゲーム上の意味・全呼出し順は今回未同定。

したがって、**3武器の基本EN消費0は確定したが、戦闘全体のEN消費0は保証しない。**
前の[PS1 EN連鎖](../ps1-en-chain/README.md)では最終u16 storeがwrapし、
今回SFCの消費sliceは0へ飽和する。この局所差は移植時に維持すべき根拠であり、
資源不足で正常戦闘が実際に実行可能という意味ではない。

### 通常／反撃の接続条件

今回見たcommit entry内ではprimary弾数helperは常に呼ばれる。
counterの弾数helperは `($0E84&0x8F00)==0` かつfull word `$0E90!=0` の場合だけ呼ばれる。
counter EN減算はその後段の弾数条件の前にあるので、同じ条件と誤ってまとめない。
helper自体に一回限りの保証はなく、同じ状態へ再度適用すれば再度減る。

## 検証と再現

- 正本SHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`、1,572,864 bytes。
- 60個の疎な命令gate、7範囲hash、8個のslot offset、3武器の固定値を保存。
- 独立読取り監査でpointer、M/X幅、分岐、隣接byte、255/0の違いを照合。
- 自作hostテスト27件を通常／`-O`で実行。ENは256値×5costも検査。
  ゲームCPUの実行oracleではなく、静的意味から書いた純計算fixtureである。
- 65816 native-mode、明示したM/X幅、通常のbinary arithmetic `D=0` とcallerの
  direct-page/data-bank contextを前提にする。線形decoderだけで全制御flowを保証しない。

```sh
python -B -m unittest discover -s analysis/sfc-ps1-rules/integration/sfc-resource-chain -v
python -O -B -m unittest discover -s analysis/sfc-ps1-rules/integration/sfc-resource-chain -v
python -B analysis/sfc-ps1-rules/integration/sfc-resource-chain/resource_chain.py \
  --rom /path/to/owned-exact-source.sfc --output /new/path/evidence.json
```

抽出は正本hashと既存自作source pinを検査し、出力は新規ファイルのみ作る。
原本bytes、全disassembly、RAM dump、原セーブ、私的URLはこの資料に含めない。

## この単位で閉じたことと残り

record+7が初期弾数として利用されること、装備group経由の使用検査と1減算、
独立したrecord+8基本EN経路までを今回の完了境界とした。
未知の自然入力・全使用資格・命中/回避/取消し/特殊戦闘・caller一回保証は残る。
ここまでのhost関数を完成したnative resource adapterとして接続してはいけない。
次に必要な独立比較候補はPS1側の弾数field→使用検査→減算の同定であり、
その結果なしにSFC groupをPS1のslotへそのまま写せない。

停止中の画像parser／配置／native skip解析には依存せず、今回その解析を再開していない。
