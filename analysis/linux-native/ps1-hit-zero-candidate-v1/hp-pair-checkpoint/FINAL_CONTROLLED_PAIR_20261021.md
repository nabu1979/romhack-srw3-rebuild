# HP維持による命中0＋反撃：限定候補の実行検証

2026-10-21 04:57 UTC。自然進行の完成セーブではなく、原本を保持した制御入力での検証。候補の一般対応・採用済み・可聴音声までの完成は意味しない。

## 確認できたこと
同一stationary確認画面から独立したHP10／HP11入力を作り、同じ最終binaryの通常○と候補□を各1回比較した（run098–101、全てexit0）。計算結果・フラグ・RNGを直接変更していない。先行入力でpilot level6→10を制御し、その後の移動・回復・てかげん再使用・stationary攻撃選択は通常操作。最終2入力は元のtarget HP1800→10または11の2byte差だけで、他RAM・非RAM・原本不変を検証した。

- 最終binary SHA256：`61cc5545a264fc55f63c2308cdfdd3cdc9505c0952a462501b970933729b5394`
- 対象：unit234 slot1 weapon867 → unit138 slot0 weapon530。actions1/0、flags3/3、正の非致死反撃。source identityと同一epoch/receipt/calculationを固定し、旧profileは変更しない。
- **HP10：実計算0/446。** □でzero-hit root側0、命中sparkをcomposed captureで確認。0側の数字・HPゲージは出さない。反撃側number/gauge rootを確認。元sound allocatorがslot1を選びSE15要求経路を1回通過、metadata復元、元commit1回、MAP復帰、通常Right入力、exit0。
- **HP11：実計算1/446。** □で両側number root、metadata復元、元commit1回、MAP復帰、通常入力、exit0。zero専用SE要求は0回。
- 各比較でHP/EN、pilot/robot/ammo行、金銭・EXP集約、action resource、immutable結果は一致。最終HPはattacker551/target10。
- **raw actors比較は両方falseのまま保持。** 差はactor1の`8019A22B`のみ、通常09／□0B（bit1）。既存評価で選択点滅位相として扱われた箇所であり、消去・正規化して完全一致と主張しない。限定比較JSONに実差を記録。

## Sound境界と安全性
当初は通常確認SE1がslot0で再生中のため0候補がfallbackした。slotタグ強制消去や強制停止はしていない。元helperがactive0を飛ばしてfree1を使う経路を、候補専用の9 block hooksで認証した。自然終了時の元cleanup経路もhost testsで確認するが、今回runtimeで実際に通ったのはslot1経路。

この1呼出しだけepoch/receipt/RAM owner/SP/RA/register役割・source hash・query結果・選択slotを検証。cleanup前に同handleのstate0を再確認し、all-full forced reuseは副作用前に拒否する。既存free0 gateは不変。元generated shard116から別コピーに9calls＋externだけ挿入し、逆変換で元bytes完全一致。元shard・control.py・既存v8／旧zero候補binaryは不変。独立レビュー後に隔離buildし、置換はbridge/presentation/派生shard116の3objectだけ。

O2／UBSan／ASan全て成功：各716800旧profile parity、1746 pair capture拒否＋全snapshot/source不変条件、708 sound拒否群、metadata/renderer所有権試験。generator逆変換とbridge順序も検証した。SEのログは**元要求経路の通過確認**で、lower open成功・スピーカーからの可聴音を保証しない。

## 未解決と保存境界
- composed captureのzero命中sparkは確認できたが、反撃数字・ゲージ付近にtexture-columnの描画崩れが残る。既存評価でもMAP描画崩れが報告されているが、今回の全artifactの原因を同定したわけではない。綺麗な表示完成とはしない。数字は元の時間差表示で、全桁同時固定ではない。
- miss、zero反撃、両側zero、他の武器/機体/特殊効果・全campaignは未対応・未検証。自然進行で獲得したLvの証明ではない。一般音声allocationを許可しない。
- source/checkpointと限定hash/数値のみGitHub保存。PST/RAM/ゲーム画像・音声/BIOS/実行ファイル/派生ゲームCは含めない。Drive ZIPは旧checkpointのまま変更していない。単独build配布物ではなく既存private recovery環境が前提。
- 本人に後半セーブを用意してもらう必要は、この限定検証のためにはない。次は表示品質の切り分け・必要な実音声確認・候補採用の評価であり、元結果を変更した成功作成ではない。

証拠：FINAL_RUN_MANIFEST.json、final-hp10-comparison.json、final-hp11-comparison.json、STATIONARY_INPUT_MANIFEST.json、SOUND_GENERATION.json、HOST_TEST_STATUS.json。以前のfallbackを含む経緯はSTATIONARY_RUNTIME_RESULTS.mdに区別して残す。
