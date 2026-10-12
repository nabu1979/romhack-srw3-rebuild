# □skip owner再配置・独立build-03のoffline検証

2026-10-12 UTC。これは既知LZ衝突を避けた次の検証carrierであり、native採用安全性・実□skip完成を認定したものではない。Redux/gameは起動していない。

## 結果

- ownerを `[801F6004,801F7004)` から `[801F6180,801F7180)` へ380 B移動
- code3908 B、padding124 B、state64 B、搬入4096 Bは不変
- state=`801F7140`、init=`801F6180`
- 既知Z_SMAP.BIN index2の出力 `[801CB000,801F6180)` とは非重複。未知writer、main/IRQ/nested stack、実RAM lifetimeは未認定
- heap除外8192 B / operand `0x80124408: 0x8000 → 0xA000` は旧build-02と同一
- map SPまで376 B、memset開始まで392 Bは既観測値との差にすぎず、安全余裕を保証しない

## 検証

- core: 元配置55件と新配置55件相当を通常/-Oで全pass。各集約JSONはbyte一致
- loader: full8＋reduced11＝19 methods、52 failure/successケースを通常/-Oで全pass
- 同じ新WRAP.EXEの生成命令と実自作coreを用いた4 contractケースも通常/-Oでpass: IRQ disabled/enabled成功、後段preimage mismatch停止、helper short-read fallback
- 上記は自作MIPS-I subsetモデル。BIOSはadversarial ABI stub、原target/BIOS命令実行なし
- media: 凍結24 safety methods＋新配置4 methods＝28件、通常/-Oで全pass
- loader/media/core各集約および媒体dryrunは通常/-Oでbyte一致
- 保護された元core/budget/core-public/loader-v2/media sourceおよびBOOT、計60 fileのhash不変

loader派生はv2 sourceのAUX/STATE定数だけを変更。全体body CRC省略という旧v2の制約、二段preimage gate、IRQ復元、o32 ABI、init前FlushCache、publication後FlushCache、helper障害時fallbackを維持する。bodyの非hook領域のruntime破損検出は行わない。

## 媒体監査

独立private build-03に1枚のみ生成し、全579,191,760 Bをreadbackした。

- 元integrated媒体との差: LBA `22, 232455, 232456, 232457, 232458, 232459, 232460` の7sectorだけ
- 旧build-02との差: LBA `232457, 232459, 232460` の3sectorだけ。残る246,252 sectorはbyte一致
- 旧版の「wrapper 1sector差分」仮定は使わず、候補byteから差分集合を算出し全媒体比較で一致を確認
- 原BOOTは媒体内でも元SHAのまま。SYSTEM.CNF以外の全既存fileは全raw extent hash＋2048 B投影hashが一致
- 既存root recordのbytes/order、PVD、path tables、CUE/tracksを保持。SYSTEM変更はBOOT対象名だけ
- 変更全sectorのEDC/P/Qを独立bitwise/long-division実装で確認。既知例外sector232604はbyte不変
- 元媒体/BOOT/CUE、旧build-01/02、元core/sourceを変更していない

## 固定hash

- build-03 disc: `b0e339d7991eb69f2458108ff3304eb52ca58634447afe04ddf2d6ef1444c416`
- private media manifest: `94aa2707bd56e996af7c35d80244d636bbcc4de22acbaa9cc4ec19c60970e69d`
- WRAP.EXE: `79b4b7cf05ecc25094859efef5b2b0fbbd45b38f9ea12e903c3fc856e0894363`
- core payload: `1ed7e941fba63cfb3a134243803eb2bec59dc23bdaa6f9cf376c1e2e94526369`
- private core manifest: `f28f2a28603ff0395b4d6b6fa6b88bf430f6febd8cb26232fea5c13910dcda48`
- loader source: `8e89d92b91c8ec234905d9b7d2959dc44ee16be8c5a9931be5bcf8383578cd10`

## 内容と再現

このpublic directoryは必要な自作source、source diff、集約証拠、README、hash表だけ。原media/BOOT、WRAP.EXE、core binary、RAM、runtime log、save/memory card、raw asset bytesは含まない。

既存の凍結source配置を前提に、ここで以下を実行できる。媒体生成やgame起動を行わない。

```
python -B run_source_tests.py
python -B -O run_source_tests.py
```

この小adapterはmedia28件とloader19件を実行する。`native_inspector` は既存working pathにあれば同一hashを確認し、なければrepoでflatten済みの `episode-title/index-cache-native-plan/inspect_native_plan.py` を同じhashで解決する。media filesystem fixtureはTemporaryDirectory内へ隔離するため、兄弟private directoryは不要。既存builder/loader/verifierのbytesは変更しない。

adapterはprivate inputを指定せず、実core contract4ケースを明示skipする。記録した4ケースを再現する場合だけ、元working layoutで `verify_shifted_loader.py --private-base /path/to/recovery-root` を実行する。入力hash不一致はfailし、skipしない。`verify_shifted_media.py` の直接実行は従来のworking layout用で、source-only/repoでの入口は上記adapterとする。

`build_shifted_media.py` のdefaultはread-only dryrun。原private入力と新coreが揃う場合だけ実行できる。新規媒体を生成するには明示 `--execute --output /absolute/path/to/shifted-layout/private/fresh-name` が必要。既存directory、symlink、scope外は拒否する。既存build-03への再実行は拒否される。game起動機能はない。

新coreは凍結coreの `build_core.build_core(code_base=0x801F6180,state_base=0x801F7140,owner_base=0x801F6180,owner_size=4096)` で生成。source/model変更は不要。manifestはUTF-8 `json.dumps(...,indent=2)+'\n'` の固定形式。

## 次の境界

observer担当へ新媒体・manifest path/hashを引き渡した。host owner captureとcore入力を新manifestにそろえたうえで、別途許可されたread-only監視付きcoldbootが必要。旧失敗runは続行しない。この工程にruntime再開・新native結果は含まれない。

## 新配置55件の凍結再現source

`verify_shifted.py` は実測時のprivate scriptのbyte不変コピー。source SHA256は `bb199612d6f07bb6264c425057dd771247d05ce35b3955c255a2bf4407299b67`。通常/-O各55 passの記録にあるsource SHAと一致し、syntax確認済み。公開copy単体で実行可能にする改造はしていない。実測時は `shifted-layout/private/verify_shifted.py` として実行し、同じprivate directoryの `protected-inputs-before.json`、candidate core/initialized/manifest、および既存 `native-build/core`、`native-plan/budget`、原private BOOTを含む当時のrecovery treeが必要。`--write` は初回の新候補作成専用で、既存candidateを上書きしない。再現する場合はこのworking layoutを別に用意し、通常/-Oを実行する。public source-only環境では55件を実行できるという主張ではない。対応するsource SHAと両mode結果hashは `evidence.json` の `core_reproduction_source` に記録した。

## source-only repo配置の独立確認

16個の自作Python sourceだけを `analysis/ps1-ui` 形状の独立TemporaryDirectoryへコピーし、native_inspectorの `/public/` と兄弟privateを意図的に作らず、上記adapterを通常/-Oで実行した。media28件・loader19件は双方pass、集約JSONはbyte一致。loaderの実private入力4ケースは明示skip。前後の全source hash一致、兄弟private未作成、game/private入力・媒体生成・game起動なしを確認した。adapter source SHA256は `e2a0841573cb591f68815c2207196b47b9f25ef06deb10753d3729764f04c2aa`。検証対応は `evidence.json` の `source_only_reproduction` に保存した。
