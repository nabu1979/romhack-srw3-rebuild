# 同名3武器の命中値: unsigned値とsigned補正を分ける

2026-10-11。対象は既に名前consumerとガンダムの武器listから対応付けた3件のみ。元データを変更せず、固定hashの入力と21箇所の原命令を照合した静的証拠である。新しいエミュレータ実行件数には数えない。

| 武器 | SFC ID / unsigned値 | PS1 ID / signed補正 | PS1の100+補正 |
|---|---:|---:|---:|
| ビームサーベル | 52 / 130 | 1 / +30 | 130 |
| ビームライフル | 56 / 100 | 2 / 0 | 100 |
| バルカン | 362 / 145 | 3 / +45 | 145 |

この3件では数式へ入る武器単独の項が一致する。ただしSFCとPS1の残りの命中式は異なる。これを同じ最終命中率・射程・弾数・地形補正の証明として使わない。

## 原consumer

- SFC `009CBD..009CC8`: 武器record+6を読み、`AND #00FF` でunsigned化して`0EE4`へ保存する。`009DCF..009DDA` は再び255maskした値に攻撃側項を足し、防御側項を引く。ここに固定100の加算はない。
- PS1 `800B8744..800B874C`: 武器record+7のbyteをeffective weapon+0E（robot+3A+20×slot）へ転送する。
- PS1 `8007B368..8007B37C`: 先行する能力項へ100を加算し、武器byteを `SLL 24; SRA 24` でsign extendして足す。`LBU`単体を見てunsignedと解釈しない。load直後の別field読取りがload delayを埋める。
- PS1表示consumer `8009A72C` も同じfieldを`LB`で読み、`80071E08`へ渡す。

名前とIDの接続は [同一対象比較](../NAME_AND_BOUNDARY_REPORT.md) と各版のname-mapping evidenceを参照。

## 移植コストに関わる点

recordのbyteをそのまま移してはいけない。SFCの130/100/145をPS1のsigned fieldへそのまま入れると、100込みの武器項が −26/200/−11になる。今回の3件では意味を保つ符号付き補正は30/0/45である。

さらに既存PS1 fieldの表現域は100+signed8、つまり−28..227。SFC unsigned8の228..255に相当する武器項はこのfieldだけでは表せない。これは表現域の算術的な制限であり、実際にその値の武器が存在するかは今回検索していない。SFC命中式自体を採用するときは、その式とデータ表現を一緒に決める。全武器への一括−100変換をここで仕様化しない。

## 再現

```sh
python compare_weapon_hit.py --sfc /path/to/source.sfc --ps1 /path/to/boot.exe --output evidence.json
python -m unittest discover -s . -p 'test_*.py'
```

`evidence.json`は選択した3値・アドレス・hash・命令gate結果だけを保存する。原record全文、ゲーム本体、font、セーブは含まない。Python6 testsはsigned解釈・表現域・保存結果の自己検査であり、実CPUの全命中処理を証明するものではない。
