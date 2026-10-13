# ガンダム3武器: 分類の役割と使用/消費の未確認境界

2026-10-13。先行する[宇宙適応表](../amuro-space-table/README.md)と同じ正本・ID対応を使い、既知の固定field **15 scalar**を再抽出した。保存済みの意味根拠だけと照合し、新しい原命令解析やゲーム実行は行っていない。

## 見つかった値

|武器 / SFC↔PS1 ID|SFC +4 rangeラベルraw|SFC +7 ammoラベルraw|PS1 +1 bit4|PS1 +0 bits6–7|PS1 +10hex raw|
|---|---:|---:|---:|---:|---:|
|ビームサーベル / 52↔1|1|0|0|1|0|
|ビームライフル / 56↔2|4|10|1|0|0|
|バルカン / 362↔3|1|5|1|0|0|

両版のガンダム搭載listでslot0/1/2との対応を再確認した。名前一致だけで選んだ表ではない。選択entryの既知list条件maskが0であることと、全ての使用条件が無いことは別である。

## 既得根拠で解釈できること

1. **PS1 +1 bit4**は、2種類のpilot攻撃入力のどちらを使うかを選ぶ。サーベルはoperand0、ライフル/バルカンはoperand1。[PS1 weapon節](../../ps1/REPORT.md#5-weapon)と `live_adapter.py` の `native_exchange` が根拠。格闘/射撃などの原UIラベルをこのbitに新たに付与していない。
2. **PS1 +0 bits6–7**は別の分類。既存のdamage入力再構成ではclass1なら防御側、それ以外は攻撃側の環境を使う。選択3武器ではサーベルが防御側、他2つが攻撃側。[地形の意味変換](../combat-boundary/live-adapter/REPORT_ja.md#5-地形の意味変換)に基づく。二つのfieldを一つの汎用「武器タイプ」にまとめない。
3. **PS1 +0x10**は既存adapterが `special_qualification` と呼んだbyteで、非0を未対応として拒否していた場所。3武器とも0だが、NT条件・level条件・使用可能判定などの意味は未確定。0から無条件使用可能とはいえない。
4. **SFC +4/+7**は既存の `name_evidence.py` がrange/ammoと名付けたraw値。射程ルール、現在弾数、使用1回の消費量や0の意味はこの抽出から証明できない。サーベルの0を無限回・EN消費・無消費のどれかへ勝手に変換しない。

武器の名称からビーム属性、MAP、移動後可否等を補完しない。SFCの武器分類bit、武器EN cost、PS1の弾数/EN cost fieldは、今回参照した保存資料では対応未確定。公開JSONの `unresolved`、`use_allowed`、`resource_delta` はnull、`resource_adapter_ready` はfalseのままとする。

## 消費側には既知の入口がある

保存済み[結果確定境界](../../ps1/result-boundary/REPORT.md#2-damage実hp反映を接続)はhandler `800957A8` 内のraw機体row `+0x18` 減算を記載し、[live能力資料](../combat-boundary/live-adapter/REPORT_ja.md#1-live-id連鎖と値)は同じ `*8013BD34 + slot×0x1E` rowの `+24/+0x18` を現在ENと同定している。この既得記述を合わせると、EN減算側の調査開始点は絞れる。

ただし、選択武器のどのfieldが減算量を供給するか、資格・残量判定、通常/反撃/外れ/中止時の消費、1回だけ確定する条件は未証明。HP所有の以前の自然戦闘観測を、EN/弾数の証明へ拡張しない。

## ここから必要な最小追加解析

固定表の再読だけで不足を閉じることはできない。次は以下の**戦闘データconsumer**が対象候補になる。TIM/parser・skip搬入/配置とは入力・処理・目的が独立しているが、今回その原命令は新たに解析していない。

- 優先1: PS1の既知 `800957A8` handler中の `+0x18` 減算量を、保存済みdescriptor準備範囲 `[80094DCC,80094E3C)` から武器builder `800B84B8` のfieldまで逆に結ぶ。対象3武器だけで、EN値の意味・0の意味・減算の条件が判定できるところまで。
- 並行するSFC側: 既知record `+7` の読取先から、初期/現在弾数、使用可否、減算writerを辿る。EN costは別途producerを同定する。現在の資料には確定したEN cost offset・ammo writer addressがない。
- 使用資格: PS1 list builder `800B81A4` の条件mask、weapon builder `800B84B8` の `+0x10` 処理、既知weapon selector `8007C33C` を分ける。反撃policyの `80093E14..80093E5C` には別の未命名特殊gateがあるが、`+0x10` と同じ条件とは扱わない。[既存反撃policy](../../ps1/counter-policy/REPORT.md#1-ps1-packed-policy-と分岐)を参照。
- SFC側の既知入口は武器list生成 `$009746–009797` と武器準備 `$009C66–009CC8`。そこから使用資格consumerを特定する必要がある。全武器AI・全戦闘へ広げない。

これは内部意味の調査であり、本人へアドレス解釈を選んでもらう問題ではない。両版の実際の仕様差が分かった後、未決の射程/消費等をどう移すかという判断が必要なら差を提示する。今回、消費方針や武器改造全除外の決定は変更していない。

## 再現

```sh
python weapon_fields.py --rom /path/to/owned_exact.sfc --exe /path/to/owned_exact_boot.exe --output /tmp/weapon-fields-new.json
python -B -m unittest -v test_weapon_fields
python -B -O -m unittest -v test_weapon_fields
```

原入力SHA-256・既得source7件のSHA-256/Git blobを照合後、選択済み固定fieldだけを読む。出力は新規fileへ限定。3回の抽出JSONは全文一致、原本hash不変。**22 host tests**は通常/-Oとも成功。未確定値を0/1や使用可能へ補完すること、同ID対応、roleの混同などを拒否する。元ゲーム実行・移植・原CPUの追加検証件数は0。

repoには自作code・少量のscalar/構造メタデータ・説明のみを保存する。原binary、RAM、セーブ、private URLは含まない。
