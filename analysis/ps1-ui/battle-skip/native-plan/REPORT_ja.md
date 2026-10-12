# □戦闘skipの限定native化計画

2026-10-12 UTC。読取り・自作容量modelのみ。新規game実行、媒体生成、原入力の変更、外部writeなし。

## この段階の位置づけ

以下はassembly前の初期調査記録。後続の[具体容量とguard切分け](budget/REPORT_ja.md)では3,908 B code＋64 B stateの縮小候補を得た。[搬入・所有権比較](../native-loading/REPORT_ja.md)で一時wrapper＋4 KiB auxの限定候補まで具体化した。自然bootと実game上のnative skipは未検証。

## 当時の結論

**原consumerをnativeから呼ぶ接続は設計できるが、現在の統合版へそのまま追加できるcode/data ownerとsource carrierは未確保。native実装へ進める状態ではない。** 余白の寄せ集めや未所有の隙間を採用しない。次は必要サイズを決め、一つの明示予約と一つの検証可能な搬入方法を同時に成立させる必要がある。

対象は保存済み最終反撃確認の、通常・両者生存・攻撃＋反撃1往復のみ。元○、unsupported入力・戦闘は原経路。原結果計算、演出setupの4 rand、cleanup、map再構成、実state確定、時間由来reseedを残す。全戦闘対応や次戦闘の乱数一致を仕様に加えない。

既存□host試作では一要求、一消費、54原callee／42drain、986 VSyncを確認済みという保存済み実測を前提とする。本調査が再実行した値ではない。通常○2,379 VSyncとの違いをnative版の実測と呼ばない。

## 1. 最小候補の接続とABI

以下は5か所のhook候補。現在の統合EXEでも18命令shapeを原EXEと照合した。独立したsourceのみの設計であり、trampolineは未assembly・未CPU試験。既存cacheのVM fetch hook `80069D30` には重ねない。

1. **入力 `8006A7A4`**。host観測点A7ACより8 B手前をnative入口にする候補。元synthetic値がまだv0にあるので、prompt-entry hookを別途作らず、synthetic=0の確認とreleased/fresh受付をまとめられる。元 `s0=s3 OR v0` をjump delayに置き、元synthetic clearをhelperで一回だけ実行。条件が揃ったときだけlocal s0へ○bitを足し、A7ACへ戻る。○/×/その他優先branch自体は移動せず、raw/mapped bank、remap、callback tableは書かない。s3、v1、at、その他live registerを保持し、scratchは専用stackへ保存する。通常handler epilogueのs0復元をそのまま通す。
2. **VM dispatch `80069AD4`**。原opcode loadとload delayを保持して `80069ADC` へ戻る。未受付prompt離脱、owner prefix不一致、再決定、join、animation rootへの遷移を扱う。既存title/cache scope hookはそのまま残る。
3. **VM handler return `80069AF4`**。元v0→v1、zero-return branchとdelay-slotのa0設定を同じ意味で再現する。`5002 → 5001 → join` を確認し、v0、v1を含む元値を意図せず変えない。原handlerへのcall/RAを付け替えない。原○も同じ原branchへ帰す。
4. **演出 `800D5660`**。70/05のsignal/table初期化後、VM stack push前。無要求／guard失敗は要求だけclearし、元a2=801606ACを再現して `800D5668` へ戻る。適合時はnative JALで原callee列を実行し、最後はv0=6001として保存RA=`800D4708` へ帰す。70 subdispatcherの原stack復元を通す。VM stackをpush/popで模倣しない。
5. **VM root再初期化 `80069850`**。専用要求状態をclearして元先頭2命令とload delayを再現する。ここは原script root設定関数であり、全hardware resetのhookと同一視しない。cold bootのstate初期化も別途必要。

adapterはhostと同じ「v0以外の全GPR／HI/LO保持」を最初の保守的なABIとする。r0は不変、元spはframeの解放で復元。16 B outgoing argument area、30保存GPR=120 B、HI/LO=8 B、adapter locals=16 Bの**160 B stack frame案**。原calleeによる追加stackは別で、合計high-water未確定。元spを固定値に置き換えず、gp/IRQ/HI/LO、MIPS-I load/branch delayとinterrupt時の保存をmodel・runtimeで検査する。全helperの実assemblyサイズは未計測で、160 Bはcode容量ではない。

## 2. 専用状態と一回要求

**64 Bの明示control state案**。magic/version、phase、armed、generation/occurrence、depth、captureした6-word VM stack prefix、decision token、canaryを収める。hostのcall countやlogは製品stateに持ち込まない。保存先の実addressはまだ決めない。

phaseはidle、decision_pending、semantic_pending、join_pending、await_animation、animation_armed、adapter_active。元Luaの遷移条件を保持する。menu11/row0/semantic0、opcode51/sub01/mode0、parameter80011D56、depth6/末尾800173B1、identity remap、raw/mapped fresh □単押し、synthetic0、occurrence内release済みを受付条件とする。通常○は要求0。

消費は同じprefix＋depth7/末尾80011E61、parameter8001845F/opcode70のとき一回だけ。無効化時にはprefix/token/armedもclearし、adapter完了から原70/0F・map復帰・外側returnまで空状態を確認する。新規codeとstateは既存BSS内flag、callback slot、synthetic bankを借りない。

native状態はsnapshotと一緒に巻き戻る。hostのSaveStateLoaded通知によるepoch clearをnativeが自動的に取得できるわけではない。旧snapshot、別build snapshot、reset途中、二度目のheap initは別の互換性検査が必要。旧snapshotへhostでcodeを注入する手法ではnative boot/copy/lifetimeを証明できない。

## 3. unsupported fallbackの境界

**最初の原consumerを呼ぶ前に、両側の全admission guardを終える。途中の失敗から原演出へ戻す設計は不可。** HP/result+4/queue/taskを一度消費すると、原演出へ戻すだけでは二重消費を防げない。hostのassert→停止をそのまま常設fallbackへ翻訳してはいけない。

入口では少なくとも、flags3/2、両者生存、side word=1、初期3queue/counter=0、70/05初期化済み、両loaded limit commandが既知70/0E・1/1、対応descriptor整合と通常counter条件を検査する。両scriptのoperandは入口で先に読めることを確認する。現在の実行RAMでは両方の該当commandが存在する。

70/20の分岐はflags3/2だけで決まらない。原sourceはside mode bits、side0の対応descriptor `80156278+6` にも依存する。今回入口のside=1、当該+6=0が、最初500B・次5001の限定条件を支える。これをguardから落とさない。flags・side・descriptorのcallee間不変性とqueueの有限drainをsource/modelで詰め、未対応scriptの確実な識別も終えてから消費する。

適合時の呼出順は原70/0E→70/13→攻撃EN→被攻撃EN→HP enqueue→3queue zeroまでD0B98→70/20を両側。表示HP/result+4、side/phase/counter/taskの所有者は原callee。raw HP、damage+2、seedを直接書かない。引数pointer8013BF78だけを保存し、元loaded limit operandへ一時変更、完了で復元する。

現在の残件は、preflight後にguard違反が起きないことと異常drainの扱い。これが証明できないうちに「unsupportedは常に安全に元演出へ戻せる」とはしない。fixture外は消費前に拒否する。後段異常からの復旧仕様を新たに選ばない。

## 4. 実在する容量とlifetime

現在のnative opening/frame/title/cache統合EXE SHA256は `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`。

- BSSは `[8013BE70,8015D970)`。BE70はsigned ADDIU。直前は元initialized payloadであり、carrierを後ろ向きに広げられる未所有paddingとは認めない。
- title source carrier `[8013BE70,8013C000)` は400 B全部が既存owner。360 B code＋40 B zero。
- boot source `[8013C000,8013C080)` は128 B枠中120 B。次のcache carrier `[8013C080,8013C800)` は1,920 B中1,832 B code＋88 B zero。sourceの前後は隣のownerまたはloaded end。
- copied cache owner `[8015D974,8015E174)` は2,048 B。metadata64＋code1832＋padding88＋guard tail64。tail64は監視契約であって空きではない。
- copied title owner `[8015E174,8015E304)` は400 B。code360＋zero40。
- padding88＋40=128 Bは既存ownerの一部。bootstrapの残り8 BはBSS後消えるため、常設code枠と足せない。padding/tailの変更は既存hash、zero監視、初期化/実行whitelistの変更を伴う。
- opening helperは既存416 B全部使用。frame pool末尾67 Bには原byte保持契約があり、本案のcode/state枠に数えない。

現heapはbase8015E304、size00099D00、end801F8004。専用領域をN B足すなら、Nを16 Bの倍数としてbase+N/size−Nを同時に変え、元終端を維持する。元BSS clearの範囲と4 B gapは変えない。**heap operandの変更は予約の算術であり、媒体codeの搬入や固定writer除外の証明にはならない。**

直後の既知固定copyは `[8015E6AC,801606AC)`、8,192 B。現heap頭との差は936 B、16 B単位でこれに触れない拡張は最大928 B。ただし936 Bの間がfreeである証明ではなく、全writer境界でもない。928 Bにcode＋64 B stateが収まるかは未assemblyで未確定。944 B以上の単純head拡張は既知copyと重なるため採用しない。全RAM gap探索はしない。

codeをbootで搬入する場合は、loaderが読み込むsource carrier→明示destinationへcopy→FlushCache→原entry→元BSS消去→heap init→request state初期化の順序を再検証する。carrierのzero部分をstateとして使うなら、BSS後のコピー先zeroも初期化ownerとして明示する。現bootstrapの残り8 Bで任意の追加copyができると見積もらない。

## 5. 小規模EXE延長と既存ISO手順の比較

現媒体のISO metadataを直接読み、原/既存builderの契約と比較した。

- BOOTはLBA230042、1,232,896 B、602 sectors、終端exclusive230644。fileがsector境界ちょうどなので、1 Bでも延長すれば次sectorが必要。
- **次sector230644はZ_SMAP.BIN所有**。同fileは1,445 sectorsで232089まで続き、その次はTHIRD directory。先のSYSTEM.CNF移動で作った追加sectorは既に使い切っている。
- SYSTEM.CNFは既存の232455に移動済み。残るISO未割当runは232456..232605の149 sectors。owner不在の証明ではなく、末尾sector232604には既存parity例外もある。
- BOOTを1 sector増やして単独移動するには603連続sectors、149に対して454不足。隣接Z_SMAPだけをtailへ移すにも1,296 sectors不足。隣接fileを1 sector後ろへずらす案は後続directory/filesへ連鎖し、少量のBOOT延長という理由だけで既存範囲に入らない。
- 既存cache builderは「BOOT+1 sector、SYSTEMだけ選定位置へ移動、他file LBA不変」の専用手順。統合builderはEXE/jobの同サイズ変更のみ。どちらも今回の一般re-layoutを受け付ける汎用再構築器ではない。sector EDC/P/Q・両endian metadata処理の部品は再利用可能でも、配置/直接LBA readerの検証は別途必要。

したがって**既存手順のままのEXE小延長は不可**。新しい単一helper extentを別途ロードする案なら全後続fileの移動を避けられる可能性があるが、cold-boot CD load、完了待ち、code copy/FlushCache、source sector ownerの新契約が必要。現copy-only bootstrapの承認済み経路と同等とは扱わず、ここでは採用・生成しない。

## 6. 次の判定条件

1. 上記のsource-only native制御をassemblyし、code・定数・5 trampoline・初期化・64 B stateの総量を実測。全体未計測を推定サイズで埋めない。
2. 一つの専用code/state ownerと搬入carrier/loaderを選び、source・destination双方の上下境界、boot/BSS/heap/IRQ/lifetimeを固定。現ownerからの拡大には新たな検証が必要。
3. preflightを完全な消費前判定にし、通常○／unsupportedは原命令・元branchへ戻ること、callee後に元演出へ誤fallbackしないことを静的/model検査。
4. その後に限定native build/自然boot試験。opening/frame/title/cacheを保持した状態で、○通常と□、入力負例、両側原consumer、8draw、cleanup/commit、outer return、専用ownerの全read/write/execを確認。新native命令数でframe境界が変わりうるので、hostの8draw一致をnativeへ持ち越さない。原時計/reseedは補正しない。

## 再検査

`python -B battle-skip/native-plan/inspect_capacity.py` は原/統合EXE、既存builder、入力source、現ISO metadataを読取るだけ。18命令shape、carrier/code hash・zero尾、heap算術、ISO境界を確認。`--test` は容量model4件。通常/`-O`とも合格、両evidence JSONはbyte一致。元source hash不変。disc全体hashの再計算、全RAM/全scene監査、native helper assembly、game runは行っていない。

成果物はこのdirectoryの報告・自作source・集約・test logのみ。原game/BIOS、dump、snapshot、card、画像、機械語列は含めない。
