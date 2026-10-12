# 武器改造reader・加算・装備生成の除外境界

原SLPS-02530 EXEをread-only走査した。ゲーム実行・patch・元データ書込みはない。対象SHA256は `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。

## 確定した接続

- raw機体workの武器段階は `row+7+slot//2`、effective機体では `row+6+slot//2`。偶数slotが上位nibble、奇数が下位nibble。原copyの800B6490が+7を読み、800B6498が+6へ書く9-byte loopも照合した。機体改造5項目とは別。
- getter `800B8A14` のdirect J/JAL参照は6件。購入可否/購入/previewの3件 `800A9A40 / 800A9B74 / 800AE9D4`、装備list生成 `800B8368`、威力加算 `800B8550`、特殊購入候補検索 `800B89A0`。
- weapon builder `800B84B8` はrecord+5をbase威力に置き、record+8下位nibbleと `[80033D78]+20×type` から段階数分の増分を加える。呼出し `800B859C` → mutator `800B8B9C`。
- 通常増分tableは10要素。合計は引数時点でu16へ狭められる。0ならmutatorは書込みを行わない。正の加算後は **65535** で飽和する。
- weapon list builder `800B81A4` は20箇所からdirect callされる。装備更新系script側の呼出しもあるため、自然戦闘だけがreaderではない。

全payloadを4-byte整列で走査した参照一覧を `evidence.json` に保存する。データを命令と解釈する可能性を除外した全実行経路証明ではなく、constructed pointer・overlay・別入力の不存在も証明しない。

## 加算0だけでは除外を完了しない

威力加算だけを止めても、getterを読む購入・表示・装備生成が残る。getterに0を返す独立候補なら既存raw段階を壊さず既知6読者の観測段階を0にできるが、**実装も実行もしていない**。別経路の購入・費用引落し・一時preview書込み・同期を止めたことにはならない。

さらに、PS1 native base威力を保つこととSFC base値への対応は別。武器改造除外をSFC ID/stat adapterの代用にしない。

### stage11に依存する装備entry

list entry flag0x80は、直近でgetterを通過したentryの観測段階（sp+18、初期0）が11以上であることを要求する (`800B8334..8344`)。値は800B8374でのみ更新され、途中の条件でskipされたentryは更新しない。したがって加算を0にするだけでは、この段階依存をなくせない。

ただし原固定robot table **408record** の `+30` から4-byte終端entryを走査した範囲では、flag0x80 entryは **0件**。stage11向けcodeが存在することを、この単品版で特殊購入が自然に発生する証拠にはしない。script/custom/runtimeから供給する別listの到達性は今回未確認。不存在を根拠にcode自体の除外漏れを許容するという意味でもない。

## 上限の限定訂正

先行combat-boundaryの2体固定live adapterには、native武器加算後を65000に制限する式がある。原weapon mutatorの上限は65535であり、65000は後段のdamage routineにある別の上限だった。

- 先行の対象power500/420、native再構成336/326、SFC prepared core325/357は変わらない。
- 原固定weapon table **1331 indexed entries（1330 unique records）× 通常stage0..10** の今回走査でもnative power最大は15800で、どちらの上限にも達しない。
- 先行成果は固定入力の証拠として保持する。そこから任意の武器入力へ65000式を一般化しない。新しい `native_power` は原65535飽和とsum→u16を表現し、65000との差を負対照で検査する。
- この走査は原tableと通常stageのみ。stage11のmenu一時状態や将来の変更値を網羅した実行試験ではない。

## 検証

```sh
python -B audit_consumers.py /path/to/owned_exact_boot.exe --output new-evidence.json
SRW3_EXE=/path/to/owned_exact_boot.exe python -B -m unittest -v test_consumers
SRW3_EXE=/path/to/owned_exact_boot.exe python -O -B -m unittest -v test_consumers
```

14 testsを通常/-O双方で実行。原本hash・全direct参照、u16境界、stage10/11、LUI+負offsetのunsigned誤解釈、既存出力/dangling symlink拒否を検査した。数千のhostループをゲームCPUケース数には加算しない。原opcode群、ROM/EXE、RAM、save、画像を出力しない。
