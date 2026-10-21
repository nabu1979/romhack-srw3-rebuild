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

## flag bit0とbeamの有限静的照合
結果bit0は800972FC..80097310で選択武器effective+32 bit0からコピーされる。構築800B85B4..C8でmaster byte0 bit6からbit0、800B85FC..8610でmaster byte1 bit7からbeam bit9を独立生成する。hit bit1設定やバリア0経路はbit0を補わない。

既存武器pointer array8002BD5Cから最初record8002D228までの構造境界は1331個の4byte entries。全pointerが非減少・先頭record以降・既存実行ファイル内であることを検証した。この構造境界内でbeamは207件、bit0=1は212件、両方は0件。1331は明示宣言された件数ではなく構造推論であり、追加武器や動的改変を含めた全可能性の証明ではない。元実行ファイルSHA256は2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319。

実際の最終入力actor10はunit1（Gundam）。beam rifle slot1/weapon2はbit0=0で、候補のprimary flags3を満たさない。既存tableと確認した構築経路ではbeamバリア0と現候補分類は構造的に不整合であり、単に後半セーブを待つことは適切な解決ではない。ゼロ全体が不可能という意味ではなく、HP10維持等の別経路は残る。次の開発判断は、別の実計算0経路が現候補へ適合するかを先に確認するか、beam専用の分類・effect・renderer境界を別設計として検証すること。今回はcode/admission変更も追加gameplayも行っていない。
