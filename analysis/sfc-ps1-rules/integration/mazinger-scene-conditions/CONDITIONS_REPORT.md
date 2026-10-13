# 冷凍ビーム場面の使用資格・既知防御EN20の境界

2026-10-13。保存済みPS1 run46、同名/実装備対応、既得SFC consumer意味と固定表を突き合わせた。追加解釈は既にhash固定されたselection末尾009860..0098B7と、その既知prefixのcache複写対応だけ。外部callの追跡、ゲーム/CPU起動、RAM読取り、adapter変更は0。

## 今回埋まった条件

- PS1はrun46のunit4/raw2/robot30/slot0/weapon120が、移動後・距離1・気力100・現在EN175で自然に選択/対象確定を通り、反撃を含む1往復を完走した。この1入力での使用成立であり、資格の一般式ではない。qualification byte0、list condition0は全使用条件無しを意味しない。
- SFC冷凍ビーム34は機体36slot4/37slot3の実装備。両方group8のため既知弾数gateを迂回し、record+9=0のため既知閾値gateを迂回する。既知資源sliceの残る条件は現在EN>=5。PS1の175はSFC現在ENの証拠に使わない。
- 原表でSFC武器34のrecord+0=0、bit20=false。武器名の「ビーム」からbitを推定しない。
- run46敵unit63/raw21/robot224/slot1は、固定PS1装備tableでweapon825に確定。既存同名＋実装備対応はSFCrobot135/slot0/weapon51。原表のweapon51 record+0=64でbit20=false。以前の別unit62のHP/能力/位置等はrun46へ流用せず、同じ固定robot/slot/weapon対応だけを再利用した。
- 従って両方向のincoming武器が必要条件を満たさず、保存済み通常resolutionの「命中＋incoming bit20＋被攻撃側1907bit80＋被攻撃側EN>=20」の既知producerは不成立。被攻撃側能力/ENを仮定しなくても、この否定は成立する。

## 「全追加効果なし」にはしない

上の否定は、producerへfreshなresult bit2000で入る既知経路だけ。stale bit、他writer、別経路、他の防御/特殊効果まで否定しない。冷凍ビームを撃つ側の基本5と、攻撃を受ける側の追加20はownerも別である。

PS1では両sideのdescriptor追加EN0と、175→170・95→95が保存観測された。これはSFCの自然総消費や全防御効果noneの証拠ではない。SFCの実script順、全cost writer、一回commitは未確定のまま。既存adapterのUNKNOWN/人工条件は変更せず、総EN5確定やnative解禁を行わない。

## 使用資格の具体的な残り

保存済みselection span00979A..0098B7の意味として確立しているのは、record+6/+7→7F7C60、+8/+9→7F7C80の複写、0097F9..00985Eの弾数/EN/+9閾値gate、reject bit8000（00988A）である。追加の使用資格consumerはこの保存成果では意味未確定。

record+4のrangeラベルraw1は両武器で確認したが、P属性、最小/最大射程、距離算出、移動後可否、対象/環境適応の規則全体を証明しない。PS1の移動後・距離1・気力100をSFC資格へ代用しない。

### 既存selection末尾87 bytesだけを追加確認

既存spanのhashとM16/X16前提を再利用し、009860..0098B7を確認した。次のいずれかなら外部call0098C7へ進む。

1. word0E88とword0E8Aが等しい
2. 選択slotのword7F7C20 & 00C8が0088
3. 選択slotのword7F7C40 low byteが1

いずれも満たさなければslotの7F7C00にbit8000を立てる。0098C7の戻りcarryがclearなら当該枝を通過し、setなら同じ拒否bitを立てる。後半は全選択entryのbit8000をANDし、全entry拒否のときcarry set、1件でも非拒否ならcarry clearで戻る。これを個別武器の無条件使用可と同一視しない。

既知prefixの複写Yoffsetも限定確認した。装備word&03FFから武器pointerを解決し、0097C9のY=4、0097CCのM16 load、0097CEのstoreでrecord+4/+5をslot7F7C40へ複写する。したがって今回3mountのlow byteはrecord+4=1となる。実runtime listへ当該mountが載り、正しいcache複写と前の資源gate通過を前提にすれば、0E88/0E8Aや分類mask値に依存せず0098C7へ進むことまで確定する。この枝の判定に0E88/0E8Aの意味は不要となった。

0098C7は入口とcarry役割だけ記録して止めた。選択spanの残る判定はそのcalleeのcarryであり、さらに前段009746が作る実list membershipと自然現在ENは未観測。射程/移動後/適応の全意味や使用成立はまだ確定しない。

次の有限対象はその単一call0098C7。前段009746..009797のlist生成へ戻る必要があるかはまだ未判断。必要入力はSFCunit/実装備slotと上記cache、1786+index現在EN、calleeが参照する未同定入力。移動済state、双方座標/環境/対象IDがそのどのfieldへ対応するかは未確認であり、推定値を渡さない。今回外部callへは拡張していない。

## 自然観測が必要な場合の最小案（未実施）

既知bit20不成立の証明に新観測は不要。SFCの「この1入力で使用成立」だけを埋めるなら、初期variant36の冷凍ビームを通常操作で1回選択し、対象確定の受理までを見る。

記録はunit/robot36/slot4/weapon34、直前1786現在EN・1607閾値対象値、移動済state、双方位置/環境/対象、選択受理。最初の受理で停止し、拒否されたら最初の拒否地点で停止する。これで自然な1入力の資格成立は判定できるが、全資格の一般式、SFC総消費、準備/追加/commit順は埋まらない。初期variantの根拠は別の同時成果に依存し、この報告単独ではPS1とのvariantを選ばない。

## 再現

公開候補はconditions.py、test_conditions.py、conditions-evidence.json、conditions-source-pins.json、conditions-validation.json、本REPORTの6点。元bytes、listing、RAM、画像、private URLを含まない。

```
export CONDITIONS_REPO=/path/to/repo
export SFC_ROM=/path/to/owned-exact.sfc
export PS1_EXE=/path/to/owned-exact.exe
python -B conditions.py --repo "$CONDITIONS_REPO" --rom "$SFC_ROM" --exe "$PS1_EXE" --output conditions-recheck.json
python -B -m unittest -v test_conditions
python -B -O -m unittest -v test_conditions
```

CLIはmodule directory内の新規出力のみ。13件は抽出/範囲/unknown維持の回帰試験で、戦闘fixture増設でも原CPUのoracleでもない。原本未指定の場合は実原本を使う3件をskipする。実行結果はvalidationを参照する。
