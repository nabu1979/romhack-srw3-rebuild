# 非同期EFFECT読込3件の索引対応

今回の既存観測にあるRA=`8005A504`、LBA212756の1sector readを、**EFFECT.BINの索引header取得**と分類する。後続payloadは原索引表との一意照合でindex179、180、181に対応する。queueのindex fieldを直接観測した結果ではない。

## 原EXEの接続

- `8005A2F0..8005A418`：job+18のsizeが-1の場合だけ索引取得側へ進む（条件は`8005A31C`）。fileの先頭位置をSetlocし、通常stride8では`ceil((index+2)*8/2048)` sectorsを準備する。
- `8005A4FC`：下位read `80100C10`を呼び、復帰先が`8005A504`。jobの次stateへ進む。
- `8005A584..8005A808`：完了を確認後、read先＋index×strideからoffset pairを解釈。job+10へpayloadのfile内offset、job+18へ論理bytesを設定し、payload位置とsector数を準備する。
- `8005A558`：次の下位readを呼び、復帰先が`8005A560`。したがって最初のreadはpayload本体ではなく、その位置と長さを解決するための索引取得である。

## 一意照合

原EFFECT先頭LBAは212756。今回の3headerは各1sectorで、原loaderのprefix式がこの範囲に収まるindex0..254を照合対象とした。

各indexについて、原表の二つの32bit値から `file内offset=index*8+first`、`logical bytes=second-first+4` を計算する。観測payloadの `file内offset=(LBA-212756)*2048+sector内offset` と要求sector数の双方が一致する有効entryを探す。各要求で候補は1件だけだった。

| 対応index | file内offset | 論理bytes | payload LBA | sector内offset | 要求sectors | 一致候補数 |
|---:|---:|---:|---:|---:|---:|---:|
| 179 | 2263351 | 24587 | 213861 | 311 | 13 | 1 |
| 180 | 2287938 | 15178 | 213873 | 322 | 8 | 1 |
| 181 | 2303116 | 3909 | 213880 | 1164 | 3 | 1 |

同じEFFECT先頭sectorを繰り返し読んでいることは、索引metadata保持を比較する根拠になる。一方、保持bufferの所有権・寿命、部分cacheのindex/range guard、fallback、安全な接続方法はこの照合の検証範囲ではない。3回分の待ちをそのまま短縮可能時間として扱わない。

## 再検査

`check_resource_sizes.py`に既存の4入力引数と、今回の既存event fileを指す`--events`、freshな`--output`を渡す。原disc・EXE・inventory・独立decoder・event fileのhash、3つの原EXE span、header→次payloadの対応、原表の一意一致を検査し、数値/hashのみを集計する。入力pathは出力しない。

`resource-sizes.json`の`async_index_reads`に結果とsource span hashを収録。通常Python／最適化Pythonで集計JSONがbyte一致し、synthetic sector境界テスト3件も合格した。新しいgame run、RAM書込、cache実装はしていない。
