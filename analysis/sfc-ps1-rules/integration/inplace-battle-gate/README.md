# run46一戦候補: 使用資格gateで停止

2026-10-13。PS1の既存算術域 `[8007B994,8007BACC)`、312 bytesだけを対象にした
host静的確認。**run46冷凍ビーム一戦はnative候補として不採用・停止した。**
原本・本人save変更、native patch、新しいゲーム実行、tool導入、別配置・未使用RAM探索はない。

## 停止理由

マジンガー unit4/raw2/robot30/pilot85/weapon120/slot0 と、敵
unit63/raw21/robot224/pilot320/weapon825/slot1の保存profileを対象とした。
入力調査では、SFC冷凍ビームの宇宙slot1で武器適応0、対象mask0038と武器mask01C4の
交差0が確認された。保存されたSFC自然実行は距離条件で先に拒否しており、mask拒否を
自然到達した観測とは区別する。同じ対象区分のまま距離だけを縮めても交差0は変わらない。

主攻252/反撃157は資格を越えた算術診断であり、native期待damageには採用しない。
現在HP未満で10以上という数値条件だけでは、使用資格の不足を補えない。
敵の盾資格＋special60等もあり、既存fixtureの中立helper adapterは、この自然profileの
最終modifier不発動を証明しない。

## 実寸と保証の範囲

既存自作builderを再生成した結果:

- damage core: 208 active bytes + 104 NOP = 312 bytes
- 独立final関数: 116 bytes。host oracleのまま、native連結なし
- active core + final: 324 bytes。入力変換・guard・glueより前に12 bytes超過
- 原算術312 bytesをそのまま保持 + active core: 520 bytes。guard等を含まない部品合計

これらは実生成した**部品の長さ**であり、完全なguard付きcandidateや最適化後の最小値ではない。
資格gateで停止したため、完成candidateの実寸はnull。
**312 bytes一般の実装不可能を証明した結果ではない。**

旧core単体のstore/call0、load delay、HI/LO間隔、2経路のbranch delay監査は再度合格。
stack追加なし、既存1032-byte frameを使用し、tailにはs1=core、s2=51EB851Fで戻る。
clobberはv0/v1/a0/t0/t1/s1/s2とHI/LOに限定される。

5共有callerは8007C694、8008D5A0、80093F04、8009402C、8009527C。
旧coreにはprofile guard、native fallback、live SFC入力変換がなく、104 NOPを
対象外callerの原処理保持に使えたとは証明していない。actual callerだけを選ぶguardも、
同profileの予測・反撃準備との一貫性を自動保証しない。
算術域以前には元builder、以後には各種modifierがあり、算術入口のguardを
「戦闘全体の副作用前拒否」と呼ぶこともできない。

## 再現

公開配置は `integration/inplace-battle-gate/`。既存repo内の2自作sourceを通常の相対pathで
読む。コピーを同梱せず、実行前にSHA-256を確認する。

```sh
python -B assess_parts.py
python -B -m unittest -v test_assess_parts
python -B -O -m unittest -v test_assess_parts
```

repo外で試験する場合だけ `INPLACE_GATE_INTEGRATION_ROOT` に同じ2既存sourceを含む
integration rootを明示する。原ROM/EXEはこの再現には不要。

新host試験7件は通常/-Oとも合格。既存design試験9件も両方で再実行し合格した。
`require_native_candidate()` は必ず拒否する。これはhostの生成前停止であり、nativeゲーム内guardではない。
原EXEはread-only再確認し、前後のSHA-256が一致した。

`parts-assessment.json` はサイズ・hash・未成立を再生成した集約。
原版bytes/disassembly全文、RAM、snapshot、game/save、native payloadは含めない。

根拠:
- [既存core・ABI](../combat-port/connection-design/README.md)
- [5共有consumer](../combat-port/consumer-audit/REPORT.md)
- [独立最終関数の範囲](../combat-boundary/ps1-final/README.md)
- [今回の入力・資格・GM比較](../run46-profile-gate/README.md)
- [SFC冷凍ビーム自然選択の保存結果](../freeze-natural-selection/README.md)

参照ref `30912795963b1986190432d82f09f050d7a34555`。
原EXE SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。
