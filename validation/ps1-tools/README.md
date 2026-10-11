# PS1 リバースエンジニアリング・ツール検証（第1段階）

検証日: 2026-10-11 UTC。対象: `nabu1979/romhack-srw3-rebuild` に向けた小規模な道具立ての確認。

## 先に結論

**Ghidra は静的整理に使えるが、標準 MIPS の P-code 実行を PS1 の実行結果として扱ってはいけない。** 自作の小さな命令列で、PS1 の load delay と異なる結果、および GTE 演算の未実装を確認した。これらは標準の汎用 MIPS language と PS1 固有の要求の差であり、Ghidra 全体の不具合を確定したものではない。

今回の到達点は「既存 Ghidra を実行し、仕様から導いた期待値と照合した」段階。**独立した PS1 エミュレータや実機との照合はまだ行っていない。** PSX 拡張・エミュレータ・disc 工具は公式の配布元と版を調べたが、この段階では導入・実行していない。追加ツールの許可後、同じ自作 fixture を PCSX-Redux で実行して差を再確認する。

Complete Box と F/F完結編のどちらを基盤にするか、実ゲームの実装互換性、移植の可否は本検証の結論に含めない。

## 1. 実行したもの

- 既存 Ghidra 12.1.4 PUBLIC と Temurin JDK 21.0.12.1+1 を再利用
- `MIPS:LE:32:default`、raw binary、load base `0x80010000`
- 自作 Java の `EmulatorHelper` で P-code を実行し、逆アセンブル・P-code・レジスタ・PC・失敗理由を JSON に保存
- 同一 RAM アドレス `0x80018000` に、異なる2つの overlay address space を作成
- 1 core、nice +10、JVM heap 384 MiB、アドレス空間 2 GiB、90秒上限、GUIなし、実行時ネットワーク不使用

正常に測定した実行は約10.3秒、max RSS 311084 KiB。前準備の1回目は launcher の既定 heap 2 GiB が上限と衝突し、VM 起動前に失敗した。`GHIDRA_HEADLESS_MAXMEM=384m` を明示して解消した。失敗ログも `evidence/attempt-1.*` に残した。

Ghidra は script 内の失敗を含んでもプロセス exit 0 になる場合があるため、**終了コードではなく JSON の項目と期待値で判定する**。今回 GTE の失敗も隠さず記録している。

## 2. 命令列の結果

| 条件 | 仕様に基づく期待 | Ghidra 実測 | 判定 |
|---|---|---|---|
| BEQ taken と slot 内代入 | slot の値7、分岐先へ | 一致 | このケースは一致 |
| BEQ not taken と slot 内代入 | slot の値7、fall-throughへ | 一致 | このケースは一致 |
| JAL と slot 内代入 | 値5、RA=PC+8、指定先へ | 一致 | このケースは一致 |
| LW の直後に読出し、その次にも読出し | 旧値0x11、その後新値0x22 | 両方とも0x22 | PS1 load delay と不一致 |
| LW と読出しの間に NOP | 新値0x22 | 0x22 | 対照は一致 |
| LW 直後に同一レジスタへ明示代入 | 後続で0x33 | 0x33 | 対照は一致 |
| RTPS (`0x4a180001`) | PS1固有のGTE命令として処理が必要 | `copFunction` が未実装で停止 | 標準P-codeで実行不能 |

load delay の期待値は、PS1 の逆解析仕様を著者・保守者が公開している [psx-spx CPU Specifications](https://psx-spx.consoledev.net/cpuspecifications/#caution-load-delay) に基づく。IRQを挟まない条件で、ロード直後の命令は旧レジスタ値を読む。これは今回実機から測った値ではない。

実行した標準 language の `lw` は即時に destination register へ代入する。参照先: [Ghidra 12.1.4 MIPS instruction definitions](https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.1.4_build/Ghidra/Processors/MIPS/data/languages/mips32Instructions.sinc#L398-L400)。Ghidra では branch と delay slot を1回の `step` がまとめて処理したため、外部debuggerの1命令stepと回数を直接比較しない。

この7ケースは全命令網羅ではない。例外・branch-in-delay・LWL/LWR・HI/LO・IRQ・cache・DMA・GPU・SPU・GTEの演算結果や待ち時間は未検証。

## 3. PS1専用拡張の確認（sourceのみ）

候補は [ghidra_psx_ldr release 2026.07.08](https://github.com/lab313ru/ghidra_psx_ldr/releases/tag/2026.07.08)、commit `85d9efaf5693418979152c2298f776734824035b`。

- PS-X EXE loader、PSX language、GTE mnemonic/macro、overlay管理が目的
- [PsxExe.java](https://github.com/lab313ru/ghidra_psx_ldr/blob/85d9efaf5693418979152c2298f776734824035b/src/main/java/psx/PsxExe.java) で 0x800-byte header、PC/GP、load address/size、SP fields を読む構成を確認
- [PSX language の LW](https://github.com/lab313ru/ghidra_psx_ldr/blob/85d9efaf5693418979152c2298f776734824035b/data/languages/mips32Instructions.sinc#L398-L400) も即時代入。少なくともこの命令定義は、R3000A load delay の実行モデルになっていない
- [GTE instruction definitions](https://github.com/lab313ru/ghidra_psx_ldr/blob/85d9efaf5693418979152c2298f776734824035b/data/languages/inline_s.sinc#L436-L438) の RTPS は独自 P-code operation を呼ぶ。命令名や擬似Cが出ることと、GTEの数値・飽和・FLAG・latencyが正しく実行されることは別の検査項目
- 最新releaseの配布候補は **Ghidra 12.1.2 向け**。手元12.1.4との互換性は未確認。互換確認なしにそのまま本番採用しない

overlay について今回確かめたのは、標準 Ghidra に `overlay_1::80018000` と `overlay_2::80018000` を独立保存し、先頭byteが1/2に分かれることだけ。実ゲームのoverlay検出や自動切替は未検証。[拡張作者の説明](https://github.com/lab313ru/ghidra_psx_ldr/issues/19) でも、間接呼出しの参照先は実行中のレジスタ値や対象overlayの指定が関係する。

実ゲームでのアドレス識別子には、単なるRAM addressだけでなく、disc hash / fileまたはLBA / load base / overlay identity / load generation・有効区間を付ける。同じ数値のJALR先を一律に同じ関数と判断しない。これは本案件への設計上の推奨。

## 4. 動的側とdisc側の候補

### PCSX-Redux

公式 source の確認時点の main は commit `9272f4405b38affe1cf0a866691f43e628cb4a99`。公式 [Ghidra接続手順](https://pcsx-redux.consoledev.net/Debugging/ghidra/) があり、[GDB server](https://pcsx-redux.consoledev.net/Debugging/gdb-server/) でbreakpoint・read/write/access watchpointを扱う。CPU debugger は interpreter、debugger有効化が前提。[debugging documentation](https://pcsx-redux.consoledev.net/Debugging/introduction/) を参照。

Ghidra接続手順には10.3時代のUIも含まれるため、12.1.4で同じ画面・操作を前提にせず実際に接続し、PC/レジスタ/RAM読出しと停止再開を試す。GDB bridgeに失敗してもReduxの独立実行を確認できる設計にする。現環境でソケット等が拒否されれば、その制限を回避しない。

[OpenBIOS](https://pcsx-redux.consoledev.net/openbios/) は公式に自動試験用途を挙げている公開実装で、自作fixtureの実行構成ではretail BIOSを必須にしない。ただしsource buildでは別buildで、公式配布物に含まれる実際のversion/hashは取得後に確認する。商用BIOSは取得していない。OpenBIOSで動いた結果をretail BIOS互換の証明にもしない。

### Disc抽出

[mkpsxiso/dumpsxiso v2.30](https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30) はBIN/CUEとCD-XA・CDDA・LBA情報を扱う候補。単にファイル内容を取り出すだけでなく、sector layout、track、LBA、XA属性を保存できる。[公式説明](https://github.com/Lameguy64/mkpsxiso) を参照。「ほぼ1:1復元可能」というupstreamの説明は対象discでの合格証明ではない。

入力がCHDなら [MAME chdman](https://docs.mamedev.org/tools/chdman.html#extractcd) の `info` / `verify` / `extractcd` を入口にする。元CHDは変更せず、展開先を分離。現環境には `chdman` は見つからず、Debian13公式の [mame-tools 0.276+dfsg.1-1+deb13u1](https://packages.debian.org/trixie/mame-tools) が小さい導入候補。最新版MAME全体のbuildはこの検証に不要。

### REA

実行済み6.3.0のGhidra provider gateはx86/x86_64/arm/arm64で、PS1対応を確認できていない。[6.3.0の型定義](https://github.com/morluto/rea/blob/74cf9e1401fcd89482fe39c27cc898f5858e9b72/src/domain/binaryTargetTypes.ts) を参照。今回再確認した開発main `3ad5782dfdc8864879a887dc63fef682ffeb5839` の [MIPS対応文書](https://github.com/morluto/rea/blob/3ad5782dfdc8864879a887dc63fef682ffeb5839/docs/ghidra-mips.md) は、ELF32 ET_EXEC・明示o32・MIPS32r2とABI flags等の限定条件。MIPSを実行する機能ではなく、delay-slot意味論はGhidraに依存すると明記している。PS1のMIPS I / PS-X EXE / GTE / overlay対応の証明にはならない。

先行REA provider試験にはUnix socketの環境制限も残る。したがって今回はREAを前提条件にせず、Ghidraの保存データとReduxのtraceを独立して検証する。REA向けにheaderやISAを偽装して通す方法は採らない。

## 5. 用意した自作入力と次の合格条件

`generate_fixture.py` はSDK不要で0x1800-byteのPS-X EXEを生成する。商用ROM/BIOS素材は使わない。header 0x800-byte、code/data 0x1000-byte、entry/load `0x80010000`。IRQをmaskし、load delay・安全なload・branch・JALを通して、RAM `0x80010e00` に8 wordの結果と完了markerを書き、固定loopで停止する。期待値とラベル、全命令、SHA-256は `fixtures/cpu-delay.json` に保存。**このEXEのエミュレータ実行はまだ行っていない。**

許可後の検証順:

1. PSX loader: headerからPC/GP/load/SPが期待通りに反映され、コードbytesとmemory blockが合う。Ghidra 12.1.4互換を確認
2. Redux/OpenBIOS: 自作EXEを実行し、完了markerに到達、8 wordが期待値と一致。load-delayケースを標準Ghidra結果と比較
3. GTE: 既知の初期値を入れ、少数の演算の出力・FLAG・転送delayを確認。擬似Cの関数名だけで合格にしない
4. Debugger: 特定PCのbreakpoint、結果RAMのwrite watchpoint、停止中のPC/register/RAM照合、再開を確認。可能ならGhidra bridgeも同じ位置で照合
5. 自作disc: BIN/CUEの生成→抽出→再生成、ファイルhash・LBA/track/XA属性を比較。CHDは自作discをCHD化して展開の一致を確認
6. その後にユーザー提供の対象discをread-only inventory。`SYSTEM.CNF`、boot EXE、ファイル構成、overlayの手掛かりを同じ尺度で見て、基盤比較の入口にする

この段階の成果物はtool検証のみ。全ゲーム解析・巨大な移植・originalへのpatch・外部repo公開は行っていない。

## 再現ファイル

- `scripts/MipsProbe.java`: 命令単位とoverlayの実測
- `run_probe.py`: 既存Ghidraを小さな資源枠で起動
- `evidence/mips-probe.json`: 全ケースのP-codeと実測値
- `evidence/validation.json`: 対照成功と既知の不一致を区別した判定
- `evidence/run.json`: argv・resource・時間
- `evidence/tool-provenance.json`: 版、公式取得先、配布SHA、未実行状態
- `generate_fixture.py`: 次段階の自作PS-X EXE生成
- `validate_results.py`: JSONの整合性検査。PS1適合をfalseのまま保持

ローカルのtoolパスは再実行環境に合わせて設定し直す。第三者のtool binaries、ゲーム/BIOS、Ghidra projectはこの資料の配布物に含めない。
