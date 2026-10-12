# 武器購入除外と VM 復帰の独立 runtime contract fixture

2026-10-11。PS1 単品第3次 SLPS-02530 の許可された局所検証。**恒久ゲームpatchではない。** 原本 EXE、ディスク、owner save は書き換えていない。既存 PCSX-Redux build 396 (`9272f4405b38affe1cf0a866691f43e628cb4a99`) と同梱 OpenBIOS を再利用した。ソフトの新規取得・インストール・retail BIOS 使用はない。

## 結果

最終 `private-runtime-05` は **8人工case・9復帰checkpoint・機体入力前後2観測**を完了した。native命令をRedux interpreterで実行した結果で、host modelの件数ではない。検証器の23 testsも通常/`-O`双方で合格した。

- 武器の3対: 偶数slot stage3、奇数slot stage10、資金不足でcommitを直接呼ぶcase。原 `A9/1E` は資金を減らし、選択nibbleとID2の関連rowを更新した。stage10→11は人工入力であり、自然に買える特殊武器を発見した意味ではない。
- 同条件の除外候補は、武器専用dispatch cellだけを**自作8-byteの戻り値6001 routine**へ向ける。3対すべてで、raw 116行×30byte=3,480byteと通貨state 64byteが完全不変。原支払/store/同期命令は未到達。
- 6001後は原VMがsubcommand 1byteを消費し、原scriptの次 `A9/1C` を取り出す。そこで観測用stopへ進む。**これはsuccess-flow継続であり、取消ではない。** 自作候補だけでmenu/表示/全readerの除外が完成するわけではない。
- 武器除外を有効にしたまま、原 `A9/07` で機体HP段階を**0→1**へ変更。入力後・commit前は資金不変、変更raw byteはoffset3だけ。その後、原 `A9/06` と原cost tableで20,000→17,000。HP段階1が残り、全武器nibble、隣接field、他115行が不変。支払だけ残る故障は検証器が拒否する。これは機体購入の非回帰対照であり、PS1の段階・費用を最終仕様へ採用した意味ではない。
- 別の非購入caseは、自作callerの原opcode05→原choice `51/02`→原非購入script `800142EA`→原cleanup `800142F3`→原opcode08を実行した。原 `50/01` のyield時は次opcode08/depth1、再開後は正確な自作callerへ戻ってdepth0。原window/menu stateの非表示化・resetも確認した。

## 原命令と人工adapterを区別する

原EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。

`source-manifest.json` は23原範囲の開始/終端/長さ/hashを保存する。コピー量8,058byte、うち命令7,244byte。**コピーしたcode sliceとそのdelay slotは一切patchしていない。** 元データのA9 tableはfixture内だけで2cellを変更する: 1Cは次命令観測後のstop、1Eは各caseに応じた原commit/自作除外候補。その他の使用dispatch tableは必要な原pointerと観測用sentinelを明示的に構成する。原ファイルは変更しない。

人工adapterは次の4つ。hash/長さ/配置をmanifestに分離した。

1. 8byte除外候補: `6001`を返すだけ。追加data/stackは0byte、既存dispatch pointerの変更4byte。配置 `80161000` はfixture専用で、製品の安全な空きRAMを認定していない。
2. 8byte観測用stop: 武器caseの次可否判定と自作script終端。
3. 168byte raw→effective bridge: 武器nibble、HP/ENの限定コピーと分類0を作る。**原robot/stat builderではない。** native武器commit・getter・ID-linked lookup/storeはそのまま実行する。
4. 8byte sound hardware中立adapter。原音声commandのVM戻り値処理は保持し、実音声処理を実行しない。

非購入cleanupのfadeは明示的な人工既idle状態。原fade commandのidle branchは実行するが、自然なfadeアニメーションを検証していない。自作callerからchoiceまで入れた局所契約で、top menuや購入handlerからの安全な取消redirectを証明したものではない。

## 観測範囲

各復帰checkpointで次を検査する。

- 全raw 3,480byte、全通貨state64byte。公開結果には全域hash、差分offsetと最小限の選択値だけを出す。
- raw/stateの各前後16byte guard。
- VMの引数pointer、現在opcode、depth、state、使用return cellと前1/後2cell guard。
- CPUのs0..s7/fp/gp/sp/raと4KiB stack領域の上下guard。
- 支払、選択nibble、ID-linked nibble、機体段階store等の命令到達数。
- window flag、fade flag、menu/selectionの選択されたstate値。VMの26 dispatch eventsを順序込みで比較。

機体入力前/commit前の追加2観測でも全raw/stateを照合する。全RAMへのwrite監視や全副作用の不存在までは主張しない。分類による別linked-row同期は対象外で、意図せず入ると中止する。

fixtureは原本の代わりに孤立したPS-X EXEを生成し、own HOME/portable runtimeだけを使う。Reduxが作成するmemory cardは新規の空fixture用で、owner saveをロードしない。fixtureのloaded payload 1,609,728byte、bootstrap167,072byte、adapter合計192byte、人工state/guard/stack量はmanifestに分離した。これらは実装済みゲームpatchのRAM費用ではない。

## 再現と検証器

```sh
python -B build_fixture.py /path/to/owned/boot.exe fresh-private-runtime
python -B run_fixture.py --workdir fresh-private-runtime --redux-root /path/to/existing/redux/squashfs-root
python -B verify_fixture.py /path/to/owned/boot.exe fresh-private-runtime --output fresh-result.json
PS1_EXE=/path/to/owned/boot.exe python -B -m unittest -v test_contracts
PS1_EXE=/path/to/owned/boot.exe python -B -O -m unittest -v test_contracts
```

test_contractsは保存済み最終私有runtime `private-runtime-05`を既定とし、別配置は `PS1_RUNTIME` で指定できる。検証器は原hashを確認し、fixture/manifest/Lua設定をメモリ内で再構成して完全一致を要求する。空checkpoints・source ranges・identity ranges、削除adapter/binding、再hashした命令破損、観測値改変等を拒否する。host負対照23 testsを追加のゲームCPU caseへ数えない。Python生成器・検証器の出力はexclusive-create。観測Luaのobserved.jsonはrunnerの事前存在チェック後に通常writeで作るため、同時writerに対するatomic exclusionは保証しない。

`evidence.json`と`source-manifest.json`が最終の公開可能な数値/hash要約。原code入りprobe.exe、生observed.json、runtime.log、空memory card、過去試行は`private-runtime-*`に留め、**配布しない**。配布候補一覧は`SHA256SUMS`のファイルだけである。

## 試行履歴と残る境界

- 01: Lua設定serializerがtupleを処理できずbuild途中で失敗。設定欠落の起動はexit255、観測結果なし。合格に数えない。
- 02: serializer修正後、8case/9復帰checkpointの実行成功。機体stageは事前準備済み、追加boundary guardなし。
- 03: CPU stack guardと全snapshot検証を追加。実行成功。
- 04: 原機体入力 `A9/07` の0→1と入力前後観測を追加。実行成功。
- **05: 最終**。raw/state/VM隣接guard、manifest/observer/runner照合を追加。実行成功、全検証合格。初回のhost照合でtuple/listのJSON表現差を検出したが、fixtureや観測を変更せず正規化を修正して合格した。

同一のbounded fixtureを修正確認した履歴であり、5種類の自然ゲーム環境へ互換性を試したものではない。

未実装/未確認: 武器威力reader除外、全upgrade menu入口・preview/価格/段階表示除外、自然操作の取消/再選択、save/load、PS1 map/deployment、SFC側接続、whole-game完成。原本とsaveを保持していることと、これらのruntime非回帰を確認したことは区別する。
