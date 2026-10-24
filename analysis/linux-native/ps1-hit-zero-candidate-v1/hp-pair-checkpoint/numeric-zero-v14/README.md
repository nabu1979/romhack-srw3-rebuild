# v14 — 命中0を共通元計算receiptへ接続

miss（hitなし・damage0）と命中0（hitあり・damage0）を分離。元side/recipientを保ち、正数は数字/HP、命中0は既存hit-rootだけ（0数字/HPゲージなし）、missは表示対象外。個別actor/unit/weapon許可表ではなく、元計算publication・有効slot・結果/recipient/ownerの不変証明を使う。致死はまだ別契約。

## SE所有の必要最小変更

音の可聴検証は本人指定で延期。元hit SE要求はsideごと一度だけ維持する。以前のslot0=SE1＋slot1freeの固定証明では、先のhit SEが残った2回目zeroが閉じなかったため、同じ9観測hookで元4slot走査を有限に認証した。新hookやallocator変更はない。

- 元query実返値0に限り、同handleの自然終了cleanup。cleanup後は元コード同様0から再走査。
- active slotは変更せず通過。実free選択と元open後の新handle/bitmap差を照合。ED4の強制再利用は副作用前に拒否。
- 既知初期化sourceから5handles、各1sequence、pointer=BD78+B0*h、bitmapと全pointerのexact対応を検証。任意RAM pointerは許可しない。
- 開始時にzero側数以上のfree slotとfree handleを要求する保守的条件。4slot全busyは自然終了可能でも元fallback。全allocator状態の網羅ではない。
- helper call/hook/returnに同owner/epoch/receiptを保持、free0 pathの戻りも照合。元入力/計算/RNG/HPを書かない。

## 最小確認

14 focused outcome境界、有限allocatorの必要な正例/拒否（353 assertions）、bridge sideごと一回判定。全旧suite/全mode/可聴音は再確認しない。

実代表は原本を保持した独立制御入力。装備slotの1byteだけを変え、全他RAM・18非RAM sectionが一致することを照合。通常UIでbeam反撃を選択し、原計算の正primary→counter命中0を取得。自然進行の証明ではなく、結果/flags/admissionを成功用に書換えたものでもない。最初のVulcan選択はbeamではなく正counterになり、zero成功として数えず保持した。

詳細な集約runtimeは [RUNTIME_SUMMARY.json](RUNTIME_SUMMARY.json)、[build](BUILD_SUMMARY.json)、[残カテゴリ](../COMPLETION_PLAN.md)。原入力PST・raw状態・個別入力hashはrepo外。内部binaryのみ、本人用packageなし。

復元はv13内部buildを基準にbridge1TUと新context/helper headerを統合、v13 mask対応presentationは保持。`run_tests.sh`は必要なfocused hostのみ。
