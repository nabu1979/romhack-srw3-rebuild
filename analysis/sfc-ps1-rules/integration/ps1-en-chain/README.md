# PS1の武器EN寄与から現在EN減算まで

2026-10-13。本人提供SLPS-02530の原EXEをread-onlyで静的確認した。対象は既知weapon builder、descriptor準備とそのcaller、既知結果確定handlerに限定。原本・save変更、ゲーム/原CPU実行、SFC側解析、TIM画像parser・配置・native skip解析は行っていない。

## 結論

選択3武器の**base武器EN寄与**のfieldと現在ENへの経路が繋がった。

1. 武器record **+0x0D/+0x0Eのlittle-endian u16**
2. effective武器 **+0x0A u16**（robot effectiveの `+0x36 + 20×slot`）
3. descriptor **+0x16へ加算**し、同じlow16値を+0x18にも保存
4. 結果確定handlerがdescriptor+0x16をraw機体の**現在EN +0x18**から減算

|武器ID|名前|base武器EN寄与|
|---:|---|---:|
|1|ビームサーベル|0|
|2|ビームライフル|0|
|3|バルカン|0|

これは「この3武器の戦闘中EN消費は必ず0」の証明ではない。descriptorは加算される値であり、別途+0x1AからのEN減算もある。弾数消費・使用資格・最終総消費は未完成。前段で未確認だった `ps1_en_cost` は、**base武器寄与という範囲**で閉じた。旧資料のnullは当時の状態として保持する。

## 読取り・構築の根拠

weapon builder `800B84B8` の `800B8730–800B8740` がrecord+0E/+0Dを8bitずつ読み、前者を8bit左shiftしてORし、robot+36hex+20×slotへhalfword保存する。武器entryの開始はrobot+2Chex+20×slotなので、entry内offsetは0Ahexになる。異なる基点のoffsetを混ぜない。

選択3武器のrecord+10hexは全0。後段のunsigned判定 `(field−33)<18` は偽となり、該当特殊bonus call `800B8C18` は通らない。この理由で当該3entryの基本値経路を限定できる。全武器や特殊状態の効果を一般化しない。

descriptor builder `80094C70` の `80095098–800950AC` は、選択武器の値を**既存descriptor+16hexへ足す**。結果は16bitで保存され、+18hexにも複製される。加算前の値を無視した単なる代入ではない。

この加算の局所条件は、追加引数byteがFF、action/weapon byteがFB/FC/FD以外であること。使用可能・EN残量十分の完全判定ではない。モデルのslot domainは既知の0..17と上記3sentinelに限定する。

caller `8009426C` の2×2初期化loopは、4descriptorの+16hex/+18hexをu16の0、+1Ahexをbyteの0へclearする。`800947D4` の呼出しは追加引数FF、`800948C8` は別のside-array byteを渡す。caller stack+448/+452はcalleeの56byte prologue後+504/+508に対応する。

後に呼ばれる結果builder等による全descriptor変更を今回追ったわけではない。初期化0と武器寄与0が分かっても、最終的な全EN請求額0とはしない。

## 減算先は二つの役割

handler `800957A8` はloop側i=0,1に対してj=1−iを使う。

|store|読み取る額|現在ENを書き換える先|
|---|---|---|
|80095C0C|descriptor[j]+16hexのu16|元のside[j]のmap→ROBOT_WORK row|
|80095C4C|descriptor[j]+1Ahexのu8|代替/支援解決後side[j]のmap→ROBOT_WORK row|

rowは `*8013BD34 + roster_slot×30`、現在ENは+18hex。元のUNIT_WORKからroster slotを取る関係は既存[自然入力資料](../combat-boundary/live-adapter/REPORT_ja.md#1-live-id連鎖と値)とも一致した。

**二つの役割が同じrowになる場合もある。** その場合、2回目のloadは1回目の減算後の値を読む。常に別unitから消費する、または同じ減算を誤って二重に行う、とどちらにも決め付けない。

両storeの局所演算は32bit減算→u16保存であり、負値の0clampは無い。人工入力EN2、額5、追加額1なら65532になる。これはsliceの幅/丸め確認で、通常ゲームで資源不足が許可されるという発見ではない。事前の使用可否判定は別調査が必要。

この減算tailには局所的な命中/資源十分の判定がなく、handlerの早いHP0分岐からも到達する。一方、呼出しやdescriptor生成の全条件は未確認なので「外れ/中止でも常に同額消費」とはしない。slice自体に再適用防止はなく、同じ入力で繰り返せば再減算する。callerで1回のみ呼ぶ契約は別途必要。

## 検証と再現

- exact EXE SHA-256/header gate、4範囲hash、57 instruction gates、4 descriptor pointerを確認。
- 独立読取り監査は主3範囲の924 wordと、callerのclear/call周辺64 wordを原EXEと再照合した。branch/load delay、signed offset、slot stride、元/解決後の所有を確認。
- 原入力から2回の結果JSONが全文一致し、原本hash不変。
- **21 host tests**が通常/-Oとも成功。u16 byte合成、加算とmirror、sentinel、wrap、同一row/別row、0寄与、再適用、未知row拒否を含む。modular subtractionの48人工組も1test内で検査。

自作modelの検査は原命令をCPU上で実行した試験ではない。元CPU実測件数は0。公開物は自作code、選択3scalar、hash/集約/説明のみ。原binary、RAM、完全な逆アセンブル、private URLは含まない。

```sh
python en_chain.py --exe /path/to/owned_exact_boot.exe --output /tmp/en-chain-new.json
python -B -m unittest -v test_en_chain
python -B -O -m unittest -v test_en_chain
```

`source-pins.json` は既得自作定義/根拠5fileを固定する。`model-cases.json` は人工入力のみ。`en_chain.py` は新規fileにだけ書き、既存原本を上書きしない。

## この単位で閉じたこと・次に必要なこと

閉じたのはPS1の3武器のbase EN寄与field、descriptor加算の条件/幅、二つのEN減算role。消費adapter全体や移植完了とはしない。

次はSFCの3武器について、既知ammoラベルfield+7から使用判定・現在弾数・減算へ結び、EN producerを別途同定する有限単位が候補。PS1側では追加descriptor寄与、資源不足拒否、弾数、外れ/中止と1回確定が残る。どちらの消費仕様を移すかという未決判断を、未同定の値で先取りしない。
