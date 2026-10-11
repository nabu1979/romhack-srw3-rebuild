# PS1戦闘結果からHP反映・結果scriptへの代表境界

追記: 後続の[通常戦闘1回](../battle-handoff/REPORT.md)で自然なenqueueと実HP確定まで観測した。この文書自身の局所/静的検査と、その追加結果の範囲は分ける。

2026-10-11。SLPS-02530の提供EXEに対するread-only静的調査。PS1動作を必須とする方式比較用。ゲーム本体の変更、adapter実装、実戦実行はしていない。

## 結論

`8009510C` の入口だけを差し替えれば既存表示・演出を保てる、と判断できる構造ではない。最終damageはflags付きの共有recordへ二重に保存され、別handlerがHP・他のunit状態へ反映し、さらに結果依存scriptとHP表示用状態に消費される。結果依存script側にも当否・criticalと同じPRNG入口へのcallがある。

一方、通常damageの保存から実HP反映までの代表経路は元命令で接続できた。方式B（PS1表示・演出を維持しSFC互換logicを置く）のadapter調査を進める根拠になるが、分離完了や最小工数の証拠ではない。

## 1. 計算値はreturn値だけでなく共有recordになる

通常2側のcaller `8009426C` は結果recordを次の順で用意し、`800949F8` から `8009510C` を呼ぶ。

- 側0：`8013C110`
- 側1：`8013C108`
- 各recordの `+0`：16-bit flags
- `+2`：damage値。後段の実HP反映と条件付き別領域コピーが読む
- `+4`：同じdamageで初期化される別field。結果scriptが読み、消費して0へ戻す経路もある

`80095758` と `8009575C` は同じ `s2` を `+4`、`+2` へhalfword保存する。二つは初期値が同じでも、生存期間が同じではない。

`8009510C` 内の主順序は、命中値→履歴scheduler→critical→基礎damage→精神等の倍率→critical倍率→通常防御半減→特殊防御等→HP上限/撃墜判定→保存。基礎damage入口 `8007B598` だけをSFC化しても、外側の規則は残る。

元命令で確認した代表flagsは `0x0002`（この経路の命中成立）、`0x0004`（critical）、`0x0008`（撃墜判定）、`0x0030`（防御/回避等の分類）、`0x0400`（確認した吸収経路）。`0x0040`、`0x0180` なども後段分岐に使われる。全flagsのゲーム上の名前を確定した一覧ではない。

## 2. damage→実HP反映を接続

別handler `800957A8` は同じrecord配列を参照する。非撃墜・非吸収の代表経路では:

1. `8009598C` で record `+2` を読む
2. `800959A8` で負の差分にする
3. 対象unitのraw indexから `(*8013BD34) + index×0x1E` を作る
4. `80095A58..64` でその `+0x16` の現在HPへ加算、すなわちdamageを減算してhalfword保存

撃墜flagが立つと `80095DAC` へ分岐し、`80095E04` で対象HPを0にする。吸収条件では正の差分となり最大HPで抑える。対象は常に単純な「反対側index」だけで済まず、事前の支援/代替unit解決がある。

同じhandlerはraw unit `+0x18` の減算、pilot側byteの上限付き加算、unit record `+4` の `0x20000000` セット等も行う。撃墜calleeにも追加の撃墜数・気力相当の変更がある。今回の成果はこれらを含む完全な副作用一覧ではない。

したがってadapterでは、SFC側とPS1側のどちらがHP・EN・撃墜・気力等を確定するかを決める必要がある。SFC側でHPを減らした後に既存commitも動かすと、二重適用になり得る。

## 3. 同じ結果はscriptと表示用HP状態にも渡る

`80094C70` は計算用unitの現在HP/最大HP `+0x16/+0x1A` を、別の側descriptor `+0x0E/+0x10` に写す。4本のdescriptor pointerも確認した。

`800D2C00` はflagsを先に見て、通常分岐では次を計算する。

`((descriptor.currentHP - result[+4]) × 100) / descriptor.maxHP`

整数除算後の値を30/90で分け、入力script内の別offsetを選び、`800D2DD0` で `800D3108` に渡す。miss、撃墜、特殊条件はこの計算より前に別分岐する。最後のGPU描画や、全会話・全animationの走行は今回追っていない。

別の確認済み経路では `800DBC5C` が吸収flagと状態byteを条件に `result[+4]` を `80156CB8+0x770` へ加え、元fieldを0にする。`800D0B98` はこの残量を毎回 `max(残量>>2,1)` ずつ減らし、選ばれたdescriptorの現在HPを変える。吸収flagなら最大HPまで増やし、それ以外なら0を下限に減らす。これは実HPの一括commitと別の、段階的なHP表示用状態更新の証拠である。pixel出力自体は未実行。

## 4. PRNGを計算関数の外まで管理する必要

- 命中scheduler `8007C798` は `8015D730` の履歴matrixを読み書きし、条件に応じて `8010A7F0` を呼ぶ
- critical `80098224` にも同入口へのcallがある
- 結果script `800D3108` はopcode `0x0D` の分岐 `800D341C` から `800D3B50` に進み、同じ `8010A7F0` を呼んでscriptの選択肢を選ぶ
- `8010A7F0` はBIOS vector `0xA0`、selector `0x2F` へのstub。同じ入口を共有することを確認した。BIOS内部の保存場所は調査していない

これは「実戦の演出が必ず毎回何回乱数を使う」という実測ではない。実際の到達は読み込まれたscriptに依存する。しかし、SFCの乱数列を再現する設計では、計算外のscript drawも無視できない。SFC互換乱数streamを分けるか、既存側との消費契約を明示する必要がある。

## 5. 次の実装gate

方式A/B/Cの優劣をこの代表例だけで決めない。方式Bの最小adapter試験では、次を一組として扱う。

1. SFC側の能力・武器・actionをPS1側recordとside descriptorへ対応させる
2. hit/critical/kill/特殊flagsと二つのdamage fieldを整合させる
3. HP等の確定処理の所有者を一つにする
4. descriptorの表示前HP、表示後HP、消費済みfieldを整合させる
5. SFC互換PRNGと既存script PRNGの関係を定義する
6. 最初は通常hit/miss・防御・撃墜・吸収の限定経路をPS1上で通す

PS1の空きRAM、配置、timing、ロード順、save整合、全戦闘・全演出は別gate。関数入口の発見をもって、PS1実機で動く差替え部品や既存演出完全保持が完成したとはしない。

## 再現・検証

手元の合法な該当EXEを明示して実行する。入力pathは成果物へ保存しない。

```text
python inspect_result_boundary.py /path/to/boot.exe --output boundary-evidence.json
python test_result_boundary.py /path/to/boot.exe --output validation.json
python audit_result_addresses.py /path/to/boot.exe --output effective-address-evidence.json
```

入力SHA-256は `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。109箇所のinstruction gate、11範囲のhash gate、4 pointer gateが一致。14のcall/branch targetを別decoderで確認。identity・命令・非anchor範囲・pointerの改変拒否を含む9検査が成功し、入力不変を確認した。

Ghidraの限定decompileは探索補助。結論は元MIPS命令とbranch/load delayの位置を確認して記述した。今回CPU実行試験は追加していない。「9検査」は戦闘9ケースの動作保証ではない。

公開allowlistに含むのは調査source、少量の命令gate/構造情報、結果JSONと本報告。EXE、ゲームdata、font、派生実行fixture、dump、decompiler出力、私有pathは含めない。

## 追加監査：命令一致とは別に実効アドレスを検査

LUIと符号付きoffsetの誤結合を防ぐため、重要な定数EAを17例、意味として期待したaddressと独立decodeで照合した。全て一致し、今回の結論の訂正はない。

- 結果record：`0x80140000 + signed16(0xC110/C108) = 8013C110/C108`。callerのaddress形成とconsumer側のloadを別々に検査
- raw unit table pointerの格納slot：`0x80140000 + signed16(0xBD34) = 8013BD34`
- 履歴matrix：`0x80160000 + signed16(0xD730) = 8015D730`
- 側descriptor：`0x80160000 + signed16(0xD948) = 8015D948`
- 表示蓄積field：`0x80150000 + signed16(0x6CB8) + signed16(0x0770) = 80157428`

`effective_address.py` のLUI→memory検査と、限定的なLUI→ADDIU／LUI→ADDIU→memory拡張を使った。registerの同一性、全中間命令のbase破壊、control transfer、未対応命令を検査し、不確かな列は拒否する。high wordを8014から8016へ変えれば同じC110でも8015C110となり、期待する結果recordとは一致しない負対照を追加した。

共有helperの13検査と拡張の8検査、計21の単体検査が成功。さらにPRNG stubの即値を入れたregisterとJRのsource、delay slotのselector registerをdecodeし、vector A0 / selector 2Fを確認した。結果は `effective-address-evidence.json`、再検証集計は `validation.json` に保存した。

これは静的に作られるaddressの監査であり、raw unit tableの実行時pointer値やindex、分岐到達、実機accessの証明ではない。動的な対象HPのaddressは引き続き `*8013BD34 + index×0x1E + 0x16` という式として区別する。
