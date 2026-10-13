# マジンガー基本ENだけの有限HOST接続

2026-10-13。対象はSRW3に限定する。`adapter.py`は既存PS1 EN5 profileを変更せず、その保存済みbeforeから**独立した基本EN-only候補branch**を作る自作host試験。採用specは`not_confirmed`、native出力は常時拒否する。

## 接続した最小範囲

- 保存済みPS1: actor0 / unit4 / raw2 / robot30 / pilot row2 / slot0 / current EN175、冷凍ビームweapon120 / base EN5。成功した通常攻撃のidentityとtarget bindingを固定する。pilot rowは人物IDではない。
- SFC固定表: weapon34「冷凍ビーム」、record+8の基本EN5。機体36 slot4と機体37 slot3はいずれも「マジンガーZ」で実装備する。両候補はgroup8、conditional-tailなし、base ammo0・record+9 threshold0。PS1 robot30との一意variant対応は未確認。
- 対応は両候補に共通のweapon34/base5投影に限定。PS1 slot0をSFC slot4/3と同一視せず、どちらか1候補への一意化・任意cost・別武器を拒否する。
- SFC保存資料で確認したrecord+8 → clean cost pairからのTSB → 8bit EN消費という基本部分を、**条件を明示したhost fixtureだけ**で接続する。EN175はPS1保存時の値であり、実SFC現在ENの観測ではない。candidate ENはuint8範囲を強制する。

## 二つのbranch

同じPS1 before EN175から、保存済みPS1 receiptは175→170、SFC基本EN-only候補も175→170となる。PS1消費後の170を候補への入力にして165へ再消費させない。PS1 ResourceStateはcandidate commit APIに入らず、factoryへのsource入力も完全一致する未消費beforeのみ許可する。

候補commitはactor0 ENと自作revision/台帳だけを変える。HPは3000/800のまま、弾数も不変。actor1 EN95は対象外のpassthroughであり、敵のSFC cost0や反撃規則を導いたものではない。damageはSavedActionのfieldに存在せず、移植していない。既存PS1 receipt側のHP2774/583を候補HPへコピーしない。

数値一致は基本5だけの条件付き一致。自然SFC選択、実戦総消費、全使用資格、variant、製品仕様採用を証明しない。

## UNKNOWNを許可しない

`Conditions()`の全fieldはUNKNOWN。次の全項目を`HOST_FIXTURE_ONLY`という人工試験宣言で明示しなければ構築を拒否する。

1. cost pairがclear済み
2. 追加防御ENなし
3. その他のEN寄与なし
4. 通常武器の全使用資格をhost条件として仮定
5. special behaviorなし
6. 通常commitは1回だけ

`declared_host_conditions()`はこの人工条件を作るだけで、SFC自然観測や固定表から無条件成立を導く関数ではない。未知の値を0/falseとして通すことはしない。record+9=0、group8という局所情報を全使用資格と同一視しない。

最新の保存済み追加EN資料では、命中後の条件付きdamage無効化のEN20は被攻撃側participantに属する。攻撃武器基本EN5へ機械的に20を足すものではない。本adapterは追加効果を実装せず、UNKNOWNを拒否する。ハンドビームweapon323のrecord0や能力条件を冷凍ビームweapon34へ移すこともない。完全entryの条件付き5/25とscalar診断21、自然総消費の未確認を混同しない。

## 既存の安全契約を引き継ぐ

既存`resource_shadow.py`のBinding / Entity / Selection / Profile.EN5検証、保存source hashと意味投影の検証を再利用する。既存PS1のResult/profile制約やHP表示契約は変更も緩和もしない。表示drainやnative hookに接続しない。

candidateは別state型・別branch・唯一writer `host-sfc-basic-en-only`。original/native/shared writerを拒否する。binding/current resources/revision/台帳がbeforeと一致することをcommit時に確認し、primary ordinal1を1回だけ受け付ける。同じinstanceの2回目、最新stateを継承した別instance、exchange/resultの改名で同じobservationを再適用する試みを拒否する。失敗時はstateとreceiptを変更しない。

保証は既存契約と同様、**直列APIと最新state/台帳を引き継ぐ範囲**。別世界の古いbeforeコピーで完全に別instanceを作り直すglobal replay、Python private属性改変、thread競合、crash、native save/loadのexactly-onceは保証しない。host writer宣言は原PS1 writerの実停止機能ではない。

## 保存資料と再現

`SOURCE_PINS`は既存PS1 module/receipt、SFC基本経路資料、最新surcharge flag/order資料の5ファイルをpin。既存PS1検証がさらに7保存資料を検証する。`mapping-evidence.json`も独立pinし、使用scalarを意味的に照合する。hash検査だけの実装ではない。`adapter-source-pins.json`はその一覧。

source照合は自作保存JSON/README/Pythonのみを開く。原ROM、RAM、原listing、抽出script、ゲーム実行、install、外部writeは不要。TIM/parser/helper placement/native-skip停止分析への依存なし。

配置先は`analysis/sfc-ps1-rules/integration/mazinger-base-en/`を想定。`mapping-evidence.json`を同directoryに置く。draft時はworkspace内repo-candidateを自動解決し、必要なら`BASE_EN_REPO_ROOT`を設定する。

```sh
python -B adapter.py
python -B -m unittest -v test_adapter
python -B -O -m unittest -v test_adapter
```

新規34 testsを通常/-Oで実行。条件UNKNOWN、数値bool/float/null・uint8範囲、共通variant/slot、原PS1消費済みstate、別target、再適用、stale、writer共用、HP変更、source改変、hash以外の意味投影を含む。既存resource-shadowの86 testsも通常/-Oで無変更成功。テスト件数はsubtest入力組を重複加算していない。
