# GM通常damage接続の採用前設計

2026-10-13。段階名は「resolved通常命中のSFC能力・算術 → 既存表示・HP・資源接続」。まだnative candidate、patch、実行計画の採用ではない。

## 第一案

既存通常damage関数8007B598の内側で、元builder／tail／epilogueを共有し、**actual result callerの確認済みGM往復だけ、限定SFC prepared-input adapterと算術へ分岐する**。それ以外は元PS1算術へ戻す。同関数内のcodeを必要な範囲だけ再構成する案であり、旧算術312Bへの全機能詰込みを前提にしない。独立SFC final116Bは、この中立・非致死の受入れ条件には追加しない。

これは前段の予測・反撃選択・当否・乱数をPS1のまま保持する限定接続案である。SFC coreを見て武器や防御行動を選ぶ完成版ではなく、PS1選択／当否仕様を製品仕様として採用する判断でもない。

関数内での共用を第一案とし、別carrier、未使用領域、別RAM、TIM、parser、停止中helper、native skipは対象にしない。

## 変更境界と既存owner

- 調査／再構成の外枠は[8007B598,8007BC0C)。原版1652Bは既にliveな処理の長さで、1652Bの空きという意味ではない。
- 旧core差替え候補は[8007B994,8007BACC)。312Bはこの旧境界だけの容量。
- 二機体・二pilot・weapon等のbuilderは共用する。呼出し順とglobal等の副作用を対象外経路でも保つ。builderをpure functionとは扱わず、算術入口判別を「戦闘全体の副作用前拒否」と呼ばない。
- SFC adapterはbuilder完成後、coreを選ぶ直前でprepared値を作る。元raw work、actorのHP/EN/ammo、選択action、resultをここで書き換えない。
- tailは8007BACC..8007BC0Cの元契約を共用。戻りv0は80095284で外側result builderへ渡す。
- 元result builderが最終damageを+2/+4へ等しく保存する。+4は表示queue・descriptorへ、+2は後のraw HP commitへ渡す。追加HP writer、先行HP減算、新しいcommitを作らない。+4消費後も+2は残るため、exactly-onceは元commitの呼出し順で確かめる。
- 弾数・ENは既存の資源writerを唯一のownerとして残す。SFC規則と同値である対象条件を入力側gateで確定する。基本EN0だけで総EN0を断定しない。

## 5共有callerを保持する、の意味

- 8007C694（予測halfを含む防御／回避選択）: 元PS1入力・算術・tail。
- 8008D5A0（武器／target予測record）: 元PS1入力・算術・tail。
- 80093F04／8009402C（反撃policyの致死予測）: 元PS1入力・算術・tail。
- 8009527C（actual）: supported pair／prepared profile／既知の通常命中条件が一致した場合だけSFC core。対象外は元PS1入力・算術・tail。

したがって4予測callerはSFC化しない。予測値とactual coreの差は意図した段階境界として記録する。予測recordをSFC値へ事前注入せず、武器選択がSFC規則と一貫したとは主張しない。未知callerも元処理へ戻す設計であり、全callerのnative同値はまだ未実装・未証明。

## 新しいflag保存を避ける判別案

元prologueとactual callerの既知ABIから、builder後に以下を読める。原命令は実行していない。アドレス／型／原span hashはsource-evidence.jsonにpinした。

1. u32(sp+404)は元callerのra。8007B5C0で保存され、8007BBD8で復元される。まず80095284（8009527CのJAL return）と一致するか確認する。現在のraはbuilder呼出しで上書きされるので判定に使わない。
2. actual一致後だけ、u32(sp+3EC)を元caller s3、すなわちresult pointerとして使う。8007B5D0で保存された値であり、現在のs3はweapon pointerなので別物。result+0のu16でhit bit02とcritical bit04を読める。dereference前に既存side対応を確認し、敵62→GM7/slot1は8013C110、GM7→敵62/slot2は8013C108との一致を要求する（live-adapter/evidence.jsonの既存producer観測）。
3. criticalはdamage後の未来値ではない。元callerは80095224でcritical判定、80095244でbit04を保存してからdamageを呼ぶ。hit bit02も80095218で保存する。限定案では当時点のflags2/3のみを候補にする（native hit／noncritical、既知の他modeなし）。SFC RNGの再現ではない。
4. linked条件t1は元caller frame+1C8へ80095174で保存、8009524Cで読まれ、FF以外のときだけ80095260でa1|80になる。damage frame408Bを足したu8(sp+5D0)を、**actual caller確認後だけ**読む案なら、元a1 bit80をhelper越しに新規保存する必要はない。これは既知のactive caller localの読取であり、未知scratch探索や書込みではない。
5. u8(sp+3D8)はa0 bit80（予測half）。これが0、linked localがFF、fp/s5/s4が対象attacker／defender／weapon slotと一致する条件を分ける。a0 half、a1 linked、外側の実防御mode20は別の条件である。

このcaller-frame依存は限定案の明示的なABI結合である。将来のcaller再構成には追随検証が必要。まだ実装のload-delay、register liveness、分岐順、安全なpointer参照、全経路を証明していない。未知／違うcallerでcaller localやresult pointerを先にdereferenceしてはならない。既存stackのbitを勝手に借用しない。guard一時registerの候補はv0/v1/a0/t0/t1で、元算術entryのread-before-write確認後に限定する。fallbackで必要なs0、s3..s7、fp、sp、元保存slot／構造体は変更しない。SFC path選択前にs1/s2やprepared stackを破壊しない設計とし、変更が必要なら復元を含む契約を先に証明する。

## SFC prepared入力を作る場所と意味

最小版では、同定済み二機体・二pilot・二武器のL4/L2 profileからhostで導出したSFC能力を、同関数内の自作adapterの即値として表せる。**325/357を即値で返すmockにはしない**。元入力がsupported profileに合うことを確認し、prepared値をレジスタへ渡してSFC式を実計算する。容量は生成後に測る。

敵→GM: PS1 unit62→7、weapon slot1／ID825。SFC attack byte17、base武器350、武器係数100、攻撃joint95、防御合成187、防御joint90。
GM→敵: PS1 unit7→62、weapon slot2／ID784。SFC attack byte16、base武器420、武器係数100、攻撃joint90、防御合成173、防御joint95。
双方の気力100、tile damage100。敵pilot322／robot224とGM pilot170／robot211、level4/2、機体改造0・variant0・parts0、既知宇宙条件などを、実workから確認したsupported profileに限る。敵の元武器stage3はSFC威力へ加算しない。profile外level等のruntime成長計算は最小版では未対応とする。

算術は weapon_component=floor(W*Tw/100)、attack=(10*P+weapon_component)*Ma*Ta、defense=A*Md*Td、core=floor(max(0,attack-defense)/10000)、さらにtile/100。固定profileによる恒等変換・共通式抽出は許容するが、丸め順を保持し、最終damage定数返しに置き換えない。具体的な特化形は、敵の能力由来係数(520×95,187×90)、GMの(580×90,173×95)を生成し、live Ma/Mdを掛けてmax(0,Acoef×Ma−Dcoef×Md)//10000を評価する形である（Tw=100、tile=100というprofile条件の下）。汎用208Bを丸ごと複製せずに済む可能性を測る。初版の気力guardが100であっても、能力由来係数とlive両者気力から実計算し、expected325/357は比較oracleにだけ置く。

旧coreのstack読みABIをそのまま使うためにbuilder成果を一括上書きする案を第一案にしない。元tailは選択weapon flags／type、defender current/maxHPとflagsを引き続き読む。入力adapterはレジスタ中心へ改め、SFC数値と元tailが必要な構造体の意味を混同しない。別のHP／EN／ammo state、SFCの自然現在値を新設しない。現在値は既存PS1 live workを保持し、資源対応は明示したSFC規則の下で検証する。

SFCの同進行自然snapshotは製品要件ではない。今回のcore-only段階はPS1の特殊helper／資源ownerを保持し、SFC精神／防御resolutionを接続しないので、SFC初期statusとPS1後時点の投影未完了を実装必須blockにしない。SFC精神／防御能力を0に書き換える意味でもない。隣接gm-native-inputs/の確定入力と合流し、既知PS1状態をguard、後段中立を受入れ条件にする。完全SFC final/status対応は別段階。

## tailを再利用できる条件

旧coreのtail-entry契約はs1=core、s2=51EB851F。s0/s3..s7/fp/sp/ra/gp等のtail依存と既存保存slotを保つ。旧coreのclobber監査だけでは新adapterのABI合格とはしない。

通常中立・非致死で325/357なら、元tailの10..65000 clampとSFC最終の下限／HP capは値を変えない。両脚ともcoreは10以上・現HP未満で、値はu16に収まる。元800B3E88はこのEXEでzero stub。予測halfなし、吸収／特性zeroなし、熱血／魂／てかげんなし、criticalなし、実防御／回避modeなし、linkedなし、後段特殊helperの減算／半減／zeroなしが適合条件である。

このときresult325/357、raw HPは敵800→443、GM900→575が条件付き期待値。今回のPS1資源owner保持下ではEN91/80、GMの管理弾数8→7が条件付き期待値。採用済み資源観測では弾数減算1回、EN helper storeなし、descriptor側は各actorに非変更EN store2回ずつであり、変更後も値だけでなくwriter回数と対象を確認する。SFC全特殊costの移植を完了したとはしない。HP/EN/ammoを先に期待値へ書いてから元ownerを通さない。

低coreの元最小10とSFC最小1、critical1.5倍とSFC倍化などは一致しない。これらを同じtailで汎用SFC化できたとは扱わず、独立final116Bの単純な足し算が不要になるのは今回の条件付き範囲だけである。

## runtime fallbackと受入れ停止を分ける

native fallbackの予定条件は、caller不一致、pair/slot/ID不一致、half／linked、非通常／criticalな既知result flags、prepared profile不一致、既知の非対応status・地形・資源条件など。まだ実fieldへ完全実装されていない条件は、host採用gateを未成立にする。guard中にunknownを0へ変換しない。fallbackは元入力をそのまま元算術へ渡す。adapterがlocal値を変更した後に単に元算術へ戻る実装は不可。

一方、後段の盾／barrier／回避helper結果は、算術入口のguardが全て先知りするものではない。特に敵だけactive60、双方機体に盾資格があるので、既存326という結果だけで常に中立とはしない。限定試験は最後のresultを観測し、通常中立の条件が成立した脚だけを受入れる。未知specialが発動した場合、改変済み結果をvanillaとして継続するのではなく、**使い捨て試験をHP／資源commit前で停止・破棄**する。停止可能な観測位置／資源writer順序は実行計画の事前gateとする。

既存hitと非criticalは入口で読み取れる。後段modifierは別の結果受入れ条件。両者を「計算前guardで全戦闘を拒否済み」とまとめない。後段が中立でも新算術への経路・表示・commitが実行確認されるまではnative成功ではない。

## 容量と追加RAMの現在地

- 実測済み旧部品: core208B＋padding104B、独立final116B。208+116=324Bは部品合計にすぎない。
- 今回の完成candidate、guard、adapter、元算術fallbackの保持／共通化後の長さは未測定（null）。全域不可能とも、必ず収まるとも言えない。
- 使える設計余地: builder／tail／epilogueの重複を避ける、既知通常profileでは独立finalを足さない、型の合う共有計算／loadをまとめる、同関数内の制御とlive rangeを再構成する。元PS1は段階毎の/100、SFCは積差後の/10000なので、式の見た目だけで除算を共通化しない。
- 追加常駐RAM／table／frameを持たず、既存frame読取とレジスタ、code内即値だけで実現することを第一案の目標にできる。旧coreが追加RAM不要だった事実と、新adapter込みのliveness証明は別。今回「追加RAM不要を実装で確認」とは言わない。
- 同関数のoriginal live codeを削るなら、元5callerのABI、helper順、branch delay、load delay、HI/LO、signed丸め、特殊tail、外部／内部entryを保つ必要がある。旧312Bだけのentry監査を広い再構成領域へ流用しない。

## 次の最小gateと止めどころ

1. 本設計を採用前に報告し、入力側のstatus／資源採用境界と合流させる。新native/game実行・patch生成は行わない。
2. 関数[8007B598,8007BC0C)を対象にしたbounded read-only CFG／register・stack livenessと、同関数へ入るdirect encodingだけを確認する。actual callerの既知prefix[8009510C,80095284)はsaved caller local／result pointer provenance確認にだけ使う。範囲外の特殊helper本体探索へ広げない。
3. 同域の自作host設計模型でguard／prepared adapter／SFC core／元fallbackの接続を具体化し、完成した一つのcandidateの実寸を測る。原EXEを書かず、original instructionの新実行なしで、両方向325/357、対象外5caller経路、linked／half／critical／profile不一致、幅・丸め・delayとABIを検査する。元codeを再利用する箇所はhash/addressで示し、公開候補へ原bytes/listingを入れない。
4. 収まること、対象外の保持、入力・後段受入れ条件、commit前停止位置が揃ったところで、別途native試験計画を報告する。未成立なら不足した境界／実測超過／未証明livenessを具体化して止める。未測定を312B一般不可能へ読み替えず、別RAM探索や別機体探しで迂回しない。

全gate成立後の別途実行案は、同footprintの既存EXE範囲だけを書き換えた作業用媒体を通常bootし、既存controller手順でGM一往復へ進み、code同一性、HP/EN/弾数、commit回数、map復帰を観測すること。旧snapshotはoriginal codeを戻すので、「patch媒体＋旧snapshot load」だけを成立証拠にしない。hostからdamageを注入する方式は除外し、原ROM／EXE／本人saveは不変。今回はこの計画も実行しない。

今回は設計とhost scalar確認で終了。全武器・全level・全map・予測とのSFC一貫化・全当否RNG・全特殊・撃墜・campaign初期level・save移行は将来汎用化であり、この一往復の設計判断を終えるための条件にしない。

## 保存物

README.md、source-evidence.json、verify_design.py、test_design.py、validation.jsonのみ。source-evidenceはsource hashとsemantic scalarで、原bytes／raw listingを含まない。host検査は既存自作Pythonモデルによる条件付き同値確認であり、native guard実装／新PS1実行の証拠ではない。9 testsは通常／-O双方合格。50個の係数・気力比較はhost模型の式の一致で、supported native profileを50条件へ拡大しない。

公開配置はintegration/gm-native-design/。既存repoの通常pathだけを参照し、sourceコピーや原EXE/ROM/RAMはmodel testsに不要。通常配置では親directoryからrepo rootを自動検出する。別配置ではGM_NATIVE_DESIGN_REPO=/path/to/repoを設定し、python -B -m unittest -v test_design、python -O -B -m unittest -v test_designを実行する。集約再生成はpython -B verify_design.py --repo /path/to/repo。原EXEのhashは既存読取証拠であり、公開model検査が原入力を再検証したという意味ではない。
