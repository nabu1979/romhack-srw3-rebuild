# Scene 1 authenticated source adapter

2026-10-18。新しい自己完結のC++17 source adapter。既存 `scene1-actor-mapping` のexact tupleを、認証した私有SFC原本のpilot/unit/weapon値へ接続する。既存GM/Dra-C固定source moduleとScene1 lookupは変更していない。

**到達点:** exact Scene1 request →既存typed lookup→実ROM/BOOT認証→SFC source選択→明示条件下の成長/装甲/限界値。これはlive battle入力を完成させるものではない。

## APIと境界

- `decode_scene1_sources(rom, boot, request, output)` は静的sourceだけを取得する。raw pilot/SP、raw armor/limit、weapon power-tens/unsigned accuracy、選択ID/record offset/growth patternと範囲metadataを返す。neutral状態、parts、level、改造stageを推測しない。
- `build_scene1_actor(rom, boot, request, declarations, output)` は同じ実bufferを再認証・再decodeしたうえで、呼出側の明示的なneutral/parts-absent/SFC-stage宣言を検査し、既存growth/mech builderを各一回だけ適用する。
- 出力は値のみ。ROM pointer、borrowed span、growth bytes、全pointer tableを保持・公開しない。selected growth streamsはcall中だけ既存builderに借用される。
- `DecodedSources` は監査用のscalar snapshotで、変更不能な認証tokenではない。公開build関数はこのsnapshotを入力として受け取らないため、callerが書き換えたsource値を認証済みとして再利用する経路がない。
- `std::vector<uint8_t>` のROM/BOOT入力は `const&`。call中のstorage寿命と他threadからの変更禁止は呼出側の責任。
- 全失敗で呼出側outputを変更しない。SHA用allocation等の標準例外は伝播し、`Error`には変換しないが、outputも変更しない。

`Scene1LookupRequest` は既存typed fieldをそのまま使う。許可されるPS1側はscene1/robot1/pilot181とweapon1-slot0、weapon2-slot1、weapon3-slot2だけ。それぞれSFC scenario0/unit39/pilot3/weapon52-slot0、56-slot1、362-slot2へ解決する。151/10等の人物alias、別scene、別slot、未知revisionは拒否する。

BOOTのhash認証はrequestが実際のlive actorから来たことを証明しない。callerはlive tupleの出所・現在状態・actionの合法性を別途保証する。

## 認証と範囲検査

1. 既存lookupでrevision、全numeric field domain、完全tupleを検査。
2. SFCは1,572,864bytes、LoROM headerのmap mode0x20/size exponent11/checksum-complement合計0xffffを検査し、全体SHA-256を既存lookupの原本pinと比較。512-byte copier header付き等は拒否。
3. BOOTは原版1,230,848bytesまたはUI版1,232,896bytes、PS-X EXE magic、load address、payload length、各版entry PCを検査し、全体SHA-256を比較。実hashで判定したrevisionとrequestの宣言が違えば拒否。headerだけで認証したとはみなさない。
4. bank04 high-half pointerを検査し、pilot3→0x20182、unit39→0x215DC、選択weapon→0x23485/0x234B5/0x242E9のexact参照先を確認。
5. mount listは最大24wordでterminatorが必要。選択weaponは指定slotに一回だけ必要。list中のconditional mountは選択外でも拒否。
6. pilot descriptorで選んだ5growth pointer slotと参照先をpinに照合。40pointerのmetadataと次weapon-table境界から、次の異なる参照先までの50bytesを検査。streamの内容は出力しない。

selected sourceの詳細と未解決のruntime境界は [static-boundary.md](static-boundary.md)。SFC checksumを再計算する代わりに、headerの整合条件と全体SHA-256を使う。

## 明示的算術宣言

`ArithmeticDeclarations` は次をすべて要求する。

- pilotとunitの `explicitly_neutral`
- `explicitly_absent` parts
- `explicitly_sfc_armor_limit` stage semantics
- unsupported special flags = 0
- displayed level = 1..99
- armor stage、limit stage = 0..7

unknown/unresolved、不明enum、known non-neutral、parts-present、範囲外値は拒否。ROMのstatic flagが0でもlive neutralとは推定しない。1..99は算術検証domainで、通常ゲームのlevel capや初期level設定ではない。stageはcallerがSFCの意味として確定する必要があり、PS1保存値をそのまま流用する許可ではない。

成長は既存 `sfc_growth_input::build_grown_pilot`。raw baseに先頭L個のnibbleを上位→下位順で加え255cap、直感は無成長。装甲/限界は既存 `sfc_mech_input::build_upgraded_unit`。各raw baseに5×stage / 10×stageを加え255cap。既に成長/改造した値を再入力するAPIはない。

weaponはrecord+5の `power_tens` とrecord+6の `accuracy_unsigned`。既存prepared builderがpowerを一度だけ10倍する。weapon upgrade入力、terrain既定100、morale既定100、敵actor、初期level選択、size判定は設けない。

## 依存関係

変更せず再利用:

- `../scene1-actor-mapping/scene1_actor_mapping.{hpp,cpp}`
- `../sfc-growth-input/sfc_growth_input.{hpp,cpp}`
- `../sfc-mech-input/sfc_mech_input.{hpp,cpp}`
- `../sfc-prepared-input/sfc_prepared_input.hpp` の値型
- `../sfc-fixed-exchange/sha256.hpp` の標準SHA-256 utilityのみ

fixed-exchangeの `derive_actor`、selections、terrain/対戦replayはimportもlinkもしない。prepared/coreの実装はテストの明示的な合成例だけでlinkする。本adapter自体はbattle/coreを呼び出さない。依存hashは `source_provenance.json`。

## テスト

このdirectoryで:

    ./run_tests.sh

O0、O2、ASan+UBSanで同じsynthetic suiteを実行。19,008個の3weapon×L1..99×armor0..7×limit0..7の組合せ、nibble順/255cap、raw保持、単一適用、unsigned accuracy、typed lookup範囲、未知/parts/特殊状態、pointer/mount/extent/切詰めbuffer、failure-atomic、入力不変を検査。ASan/UBSanは有効、環境制約に合わせLeakSanitizerのみ無効。

`scene1_source_adapter_test_seam.hpp` は `SCENE1_SOURCE_ADAPTER_TESTING` を明示したbuild専用。認証を省略する名前付きsynthetic seamであり、production entryではない。synthetic成功の `authenticated_boot_revision` は常にunknown。fixture内容は自作で、原本growth/tableの複製ではない。production buildにはseamの実装・symbolを含めない。

私有入力のread-only検証は明示的にpathを渡す:

    ./verify_private_sources.sh ../../private/sfc-source/srw3-original.sfc ../../private/project/disc/SLPS_025.30
    ./verify_private_sources.sh ../../private/sfc-source/srw3-original.sfc ../../private/stock-extracted/SLPS_025.30

このCLIもO0/O2/ASan+UBSanで新規実装のhost codeだけを実行する。ROM/BOOTを書き換えず、入力buffer全体hashの前後一致と、最後にfile自体を再読出しした全体hashの一致を別々に確認。実BOOT認証、3武器×L1/L2/L8×2つの明示stage条件を、実入力からその場で独立読出し・再計算した値と比較、改変hash/size/header/宣言revision拒否、parts拒否、失敗時output不変を検査する。ROM/growth bytesも原本scalarのgolden literalも新規に表示・保存しない。

CLIの3core合成vectorは、認証済みsourceのL8/stage0 actorを双方へ鏡像配置し、morale100、terrain5係数100、size100を**テスト専用に明示したsynthetic environment/adversary**。live状態・自然配置・terrain・資格の根拠ではない。実装にこの100設定やmirrored opponentは含まれない。このcore部分は既存prepared/coreの成功とpower単位接続を確認するcomposition smoke testであり、damage/hit出力の独立golden比較ではない。

## 完了範囲と除外

live actor binding、自然spawnの全CFG、初期化/level-up/保存、terrain/移動、parts/status解決、武器資格/距離/消費、HP/EN/SP/弾数、hit/critical/final result、commit、observer/logger、guest/game/emulator実行を追加しない。PS1人物keyや手動反撃選択は変更しない。GitHub writeと新しいlicense grantは行っていない。
