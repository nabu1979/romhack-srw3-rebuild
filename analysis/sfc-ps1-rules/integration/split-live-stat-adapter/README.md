# post-builder live-stat adapter: 2-span再assembly・host gate

2026-10-13。[保存済み紙上案](../exe-ownership-plan/README.md)の次の有限gate。追加圧縮や早期guard案ではなく、2336B保守版のbuilder後guardを別spanへ分離した。

## 結論

**再assemblyは元関数1540B、外部guard/table820B。紙上予算と一致し、有限host比較も成立。nativeは依然禁止。**

- 元関数:active1540B＋padding112B＝既存1652B
- 外部span:guard780B＋table40B＝active820B、padding12Bを加え予約832B
- native/game実行0、EXE/媒体/patch生成0、原入力write0
- 他owner、loader/媒体LBA、安全な実配置は未証明
- 予測・当否/RNG・特殊はPS1のまま。全状態の製品fallback保証は今回対象外

2spanのactive合計2360B。元2336Bとの差24Bはspan間J＋NOPの3組であり、既存core124Bに含まれるtail移譲を再加算していない。既存builder/fallback/tail1408Bの追加圧縮は行っていない。

## 明示した2span

以下は**hostと紙上layoutの座標で、書込み許可や安全なnative配置の認定ではない**。

1. [8007B598,8007BC0C):元entryの1652B枠
   - compacted builder788B
   - 外部guardへのJ＋NOP8B
   - SFC core124B
   - 元PS1 fallback312B
   - compacted tail/epilogue308B
   - active1540B、末尾padding112B
2. 仮[8015E304,8015E644):832B
   - 保守的post-builder guard764B
   - 成功J＋NOP8B、拒否J＋NOP8B
   - source-derived table38B＋alignment2B
   - active820B、末尾padding12B

生成APIは個別spanのbytesとcode-mapをメモリ内で返す。gapをpaddingで埋めた連続payloadは作らず、nativeファイルを書き出すAPIもない。既存cache/titleの2448B、BSS、heap引数を変更していない。

spanごとのSHA256（paddingを含む）:
- 元1652B:6072556bfb0e17a7944e8deab76de6b89536a8018642bf550ea5fd2f70fa9b49
- 外部832B:2e4c0b757f7efeed0af6e48e96453bb83929e23c398b9b19dd2c7570f3bc0100

layout digest:56ab56266fc07a70edebe91b0939ac5f94acd94760561a852128c77c4851aff5
算出はspan順にlittle-endian uint32(start,reserved_bytes)とそのspan bytesをSHA256へ追加する。原bytesや実payloadは保存用成果へ含めない。

## 遠距離移譲と制御flow

既存Asm.jump()のBEQ zero,zeroはspan間移譲に使わない。新しいjump_word()はuint32・4B alignment・PC+4とtargetの256MiB領域一致を確認し、opcode2のJをencodeする。

- 8007B8AC → 8015E304:元builder完了後にguardへ
- 8015E600 → 8007B8B4:受入れ時に元関数内SFC coreへ
- 8015E608 → 8007B930:拒否時に元PS1 fallbackへ

各Jのdelay slotはNOP。JALではないためRAに書かず、SPも変えない。guardの条件rejectはすべて近い8015E608へ分岐する。guard成功後はJで元coreへ移譲し、拒否thunkもJで戻る。8015E610からのtableやpaddingへfallthroughしない。

元内部branchは分割後の正しいmappingへrelocateする。後続helperの実entry8007BC0Cは外部targetとして維持し、移動・上書きしない。元PS1 fallback312Bはbyte同一。tailは元callee-save/stack/return契約を維持する。

## source入力と所有

対象は保守版と同じ2組、2武器、宇宙、L1〜4。

- PS1 robot211/pilot170/weapon784 → SFC robot115/pilot20/weapon178
- PS1 robot224/pilot322/weapon825 → SFC robot135/pilot161・169同一record alias/weapon51

campaign初期levelは選ばずlive level診断。SFC基礎・成長L項・255cap・defenseの個別limit cap・宇宙適応をpinned ROMから生成する。表は8行のattack/joint/defenseと2武器のbase power/percentで38B。武器改造はSFC計算に参照せずbase420/350を使う。325/357の結果や固定方向damageを格納していない。

既存builderをすべて完走した後に、caller/方向slot/result、ID/level/武器、宇宙、機体改造variant/parts、neutral profile、raw/prepared moraleの保守版764B guardをそのまま適用する。新たな任意破損pointer検査等を追加していない。

追加store/frame/可変・永続stateは0。元HP/EN/ammo/result writerを唯一の所有者として残す。外部code/tableには別途832Bの実所有契約が必要であり、「追加可変state0」を「追加RAM不要」とは扱わない。

## host検証

通常Pythonと-Oで各20 tests合格。詳細validationはbyte完全一致。

- 全580命令のmulti-span CFG、load/branch/HI-LO delayを確認
- 3本のJのopcode/target/NOP、alignment・region拒否、PC+4境界を検査
- code以外のtable/padding/gapに到達しない
- 追加guardのcaller-saved temporariesは元fallback/tail境界でdead。external guardはcallee-saved/SP/RAを書かない
- 元helper target順、元store ABI、fallback312B byte同一、END helper target維持
- SFC scalar224件、negative profile61件。L4敵/L2GM・気力100は325/357
- whole-host797件:SFC229、fallback568。うち既知5caller×100の500 scalar casesを元処理と比較
- helper順・宣言引数、builder read列とGPR（relocated RA値を除く）、全store、最終RA/SP/callee-save復帰が一致

以前の分散guardで失敗前提となった負対照も再利用した。自作opaque helperがGM raw levelを2→5へ変えても、今回のpost-builder guardは5を読んで元fallbackへ戻る。元/候補とも336を返し、SFC coreは採用しない。

この負対照で閉じたのは**opaque builder実行中のraw変更**である。guard読取途中のIRQや全任意stateをatomic snapshotとして保証したわけではない。新しいinterrupt試験や一般mutation探索は行っていない。

hostでは明示code-mapを既知helperモデルと実行するだけで、実RAM・ゲーム・媒体は動かさない。helperのcallee-save/declared引数、synthetic prepared値と中立tailは従来どおり明示契約。実helper本体、native cycle、実HP/資源commitの同値証明ではない。

## 残るblockと次の有限確認

仮owner終了8015E644は、既知固定copy開始8015E6ACより104B手前。これは紙上の算術交差がないという確認だけで、その他writer・DMA・IRQ・stack・寿命の安全証明ではない。

nativeへ進む前に、少なくとも次を別gateとして成立させる必要がある。

1. 仮owner全832Bについて、既存owner・既知writer・起動clear/再初期化・heap/stack・IRQ/DMAとの所有と寿命を明示する。現時点では未調査部分を安全と推定しない。
2. guard/tableの搬入元、loader/copy、cache整合、再起動・load時の保持を証明する。元EXEの連続payload契約とheap予約は別である。
3. 媒体に格納する方法とLBA依存を別途成立させる。既存carrierを空きとみなさず、Z_SMAPその他のfileを未検証で移設しない。
4. 条件が揃って初めてnative一戦の入力/算術/commit観測計画を確認する。今回のhost成功だけではnative許可にしない。

今回これらの新しいowner探索・LBA解析・媒体生成は行っていない。停止中TIM/parser/helper配置/native skipへ接続しない。必要な根拠がそこへ依存するなら、その候補を止める。

## 再現・保存範囲

PHASE65_PRIVATEに許可済みinput root、PHASE65_REPOにrepo rootを明示する。gm-diagnostic-gate、live-stat-adapter、distributed-live-stat-adapterの自作部品をread-only再利用し、旧成果は変更しない。

このdirectoryで:
- python -B -m unittest -v test_source_stats test_candidate
- python -O -B -m unittest -v test_source_stats test_candidate
- python -B generate_candidate.py
- python -B host_validation.py

入力はpinned PS1 EXE、SFC ROM、既存battle24 RAM。公開validationは詳細case列を除く集約。原bytes/RAM/full table dump/private URLは含めず、新しいnative payloadのファイルも出力しない。
