# 制御入力による命中0と安全fallbackの検証

2026-10-21。既存の候補と通常操作だけで実行。自然進行の証明でも、候補0専用MAP演出の成功でもない。

## 入力と元計算
通常MAP操作でGundam actor10のビームライフルslot1対Dopp actor63を選択。原本を保持し、別コピーの敵raw装備slot0（raw+0x12、8019AEB0）だけ00→07にした。全RAMを比較して他の差分なし、ヘッダーと非RAM sectionsも不変。圧縮RAM長は書換えに伴い変化する。結果・flags・RNG・admission・バイナリは変更していない。

- 元入力の通常○：元計算damage474、敵HP0、EN94。MAP復帰。
- 制御入力の通常○／候補□：元計算hit flag2、damage0、敵HP474、EN89（バリア消費5）。両方MAP復帰。
- 元計算の装備再構築は8009534C→800B627C、装備数800B6CF4..800B6D14、コピー800B6D38..800B6D70。80097CECがbeam bit9を検査し、80097E10..80097EA0が装備7/16の閾値とEN消費を扱う。80095428でdamage0となる。

## 同一入力比較
両方最終VM80010D03、depth0、opcode132。HP、EN、弾数、pilot/robot行、資金・経験集約、action byte、immutable flags/damageが一致。
生actor比較はfalseを保持。actor10 row+3だけ○0B／□09、XOR2。既存ソースの選択点滅bit（800762B8..E8、描画gate80078E38..44・80078FC8..D4）に対応する。残るactor行は一致。これは静的writer/consumerによる限定分類で、全consumerや最終writerの動的証明ではない。

□ログはoriginal_branch_fallback admitted=1でMAP演出beginなし。このadmittedは0 renderer成功を意味しない。実測actions[1,251]・flags[2,0]は、候補pair条件actions[1,2]・primary flags3・counter flags2/6に不適合。正カウンターも未検証。音声driverはdummyで可聴SEを確認していない。全3実行exit0、原本と候補/v8 binary hash不変。

## 次の境界
flag bit0生成とbeam効果の整合を静的確認し、適合入力の実在を確かめる。admissionや結果を変えてこの入力を成功扱いしない。今回の0生成とfallback試験に本人の後半セーブ準備は不要だったが、自然進行の場面・候補0表示/SEは未検証。

限定hash・数値比較のみを同梱。PST/RAM/ゲーム画像/実行ファイルは含めない。既存Drive ZIPはこの報告より前のcheckpointのままで更新していない。
