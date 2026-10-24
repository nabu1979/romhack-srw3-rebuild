# bit4経由recipientの有限解決（v21）

2026-10-24。v20の共通resolverに、原helperのbit4分岐を追加する。ゲーム上の「変形」「身代わり」等の名称から推定しない。

## 追加した元分岐

`817EC`はlink targetのbit4があれば`+6`へ進み、その値がoriginal actorならFFへ戻す。計算側はhelper結果がFFならoriginal、非FFならhelper actorのrawを使う。一方commit側はFF→originalの後、さらにbit4なら`+6`へ進む。

そこで `helper_result`、`calculation_recipient`、`commit_recipient` を別々に保持し、この版は**calculation/commit一致かつfinal bit4 clear**のみ受理する。link target経由でactiveなfinalへ解決する枝、originalへ戻ってFFになる枝を扱う。original bit4＋linkFFなど、計算とcommitで別rawを指す経路は未対応。

original slot／資源owner／result indicesは不変更。original・link中間・finalの消費row、final raw・HP/EN master prefix、計算receiptを保持し再解決する。中間rowのraw本体は元helperが読まないので不要にfreezeしない。present／非withdrawnの中間row要求は元helper自体にはない、この版の保守的制約。元helper全範囲の実装完了とはしない。

通常正・非致死pair限定、alias・chain・cross-original等の拒否を維持。数字分類本体はv20から変更していない。

## linkのHP方向guard

producerは回復条件をflag0x400へ記録し、既存no-link exact集合はこれを拒否する。一方linkでは、producerがresolved opponentを使うのに対しcommitの回復判定はoriginal opponentを再構築するため、flag400拒否だけでは足りない。原`B85FC..B8610`のweapon master+1 bit7→effective bit9転記を根拠に、linked時は両選択weaponのこのbitがclearであることをentry/tickで要求する。武器ID列挙ではない。これはv20 linkの方向proofの不足を補うもので、既存no-linkの実不具合が観測されたという意味ではない。

## 必要確認

- helper→calc→commitの一致／不一致、FF/self復帰、途中row変異、alias等のfocused60件を確認。
- bridge1TUのみ隔離build。旧1164対象不変、Display ABI変更なし。
- 今回追加の実link/bit4入力は未取得。source/host確認とbuild完了まで。既存非linkの統合実回帰は[v20](../numeric-recipient-v20/README.md)を再利用し、同じ正常経路を回すだけの追加ゲーム試行は行わない。
- host合成rowをゲームsaveへ書込んだ成功例はない。固定v17 ARM成果は変更しない。

次は計算とcommitでrecipientが異なる原経路の、HP適用先・量・実行条件を確認する。全campaign/全端末の証明へは広げない。
