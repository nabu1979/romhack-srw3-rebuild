# マジンガーZ／冷凍ビームの限定固定表対応

2026-10-13。既存PS1自然観測 `unit4 / raw2 / robot30 / slot0 / weapon120` と同じ名称について、SFC原本の名前pointer・実装備・基本EN fieldをread-onlyで再抽出した。ゲーム/CPU起動、本体・save変更、新しいPS1原本読取りは0。

## 確認結果

- SFC武器34「冷凍ビーム」: pointer slot `0x22f65` → record `0x233ad`。record+7=基本弾数0、+8=基本EN5、+9=別閾値0。
- SFC機体36「マジンガーZ」: record `0x21562`、実装備slot4、mount `0x21580` → 武器34。
- SFC機体37「マジンガーZ」: record `0x21586`、実装備slot3、mount `0x215a2` → 武器34。
- 両mountはammo group8、bit15条件tailなし。実listを終端まで確認し、当該武器のmountは各機体で1件だった。
- 保存済みPS1観測は基本EN5、現在EN175→170。SFC同名2機体候補の基本ENはともに5で一致する。

機体36/37は同じ名前pointerを持つが、別能力record・別装備slotである。PS1 robot30がどちらのSFC variantに対応するかは未確認。`comparison.sfc_robot_id` と `sfc_slot` はnullのままにした。武器IDやslotの数値を版間で共用せず、EN5という値だけで旧独立例のハンドビーム323へ対応させない。この成果だけで機体対応全体や全能力の一致を主張しない。

## 名称の根拠と限界

既存 `sfc/name-mapping/name_evidence.py` と `integration/combat-boundary/live-adapter/` の名前category/ID consumer・LoROM pointer解決・既得字形を再利用した。追加は原fontの5glyphだけ。私有描画を視認し、`0xcd=マ / 0xa7=ジ / 0x2f=Z / 0x1ba=冷 / 0x1bb=凍` と読んだ。未知glyphを期待名称から補っていない。

fontは既知headerからfile `0x80856`。小glyphは `base+code*16` の16 bytes、漢字は既存4bpp出力枝が使う `base+code*32-0x1000` の32 bytes。bitmapは1bpp、左右それぞれ8×16、1行1 byteでMSBが左。私有PNGはこの式を使って最近傍拡大し、5字だけを目視した。再抽出はglyph hashを再計算するが、人間/視覚の読みそのものを自動再証明するものではない。成果JSONには意味ラベル・offset・長さ・hashのみ残し、原font・画像は含めない。

直接name encodingの限定探索ではcategory12の208件、13の256件、14の112件を調べ、機体候補36/37、武器候補34を得た。category13/index255はLoROM pointerとして解決できず未確認として明示した。他の575件は直接短名を解決したが、対象以外の名前は復号・出力していない。間接text commandや別名まで含む完全semantic検索ではない。この未確認1 entryを隠して全名称の一意性を保証しない。

## 成果と再現

- `mapping.py`: exact hash必須のread-only抽出器。一般codec・全表出力なし。
- `mapping-evidence.json`: 選択した名前/ID/slot/baseEN、根拠hash、同名variantの未確定欄。
- `source-pins.json`: 再利用した自作資料10件。既存SFC基本EN field資料とPS1保存観測を含む。
- `test_mapping.py`: 20 host tests。通常/最適化の両方で成功。原本再抽出2回一致と不変hash、1 byte違う入力拒否、版間ID/slot混同、36/37のslot入替、ハンドビーム323の代用、未知glyph、source pin変更、出力上書き/symlink/hardlink/外部path拒否を含む。
- `mapping-validation.json`: 実行結果と成果物hash。font画像や原bytesを含めない。

```sh
cd /path/to/repo/analysis/sfc-ps1-rules/integration/mazinger-base-en
export SFC_REPO=/path/to/repo
export SFC_ROM=/path/to/owned-exact-original.sfc
python -B -m unittest -v test_mapping.py
python -O -B -m unittest -v test_mapping.py
python -B mapping.py --repo "$SFC_REPO" --rom "$SFC_ROM" --output mapping-recheck.json
```

SFC_ROMなしは原本再抽出1 testをskipする。20件成功の今回の実行には原本照合を含む。CLI出力はmodule directory内の新規fileに限定する。原本SHA-256は `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`、1,572,864 bytes。SHA-1ではない。

固定表対応を閉じる資料であり、SFC自然選択・使用全資格・現在EN・実戦総消費・追加防御効果・一回commit・採用仕様・native接続は証明しない。停止中のTIM/parser/helper配置/native-skipには触れていない。
