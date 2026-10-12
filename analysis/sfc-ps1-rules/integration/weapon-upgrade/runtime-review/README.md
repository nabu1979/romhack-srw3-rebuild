# 独立監査: 武器購入commit除外の限定runtime契約

2026-10-11。最終人工fixture 05を、実装担当とは別の期待値・配置検査で再監査した。**限定された契約について合格。ゲーム本体への採用、武器改造全体の除去、自然操作の完了を承認するものではない。**

## 確認結果

- 8人工case、9復帰checkpoint、機体入力前/commit前の2観測を確認した。
- 原武器commitの3条件は、20,000→12,000、100,000→10,000、50→16,769,266。最後は `(50−8,000) mod 2^24` という原commit直接呼出しのunderflowであり、独自の改善はしていない。
- 原commitは選択rowとID2の関連rowの対象nibbleだけを、段階3→4または人工段階10→11へ変更した。他方のnibble、HP/ENなど他field、他rowは比較範囲内で保存された。
- 同条件の除外3caseは、全116行×30byte=3,480byteと全通貨state64byteが不変。対象元store/同期の到達数は0、除外候補の到達数は各1。
- 武器除外を有効にした機体対照は、**元A9/07でHP段階0→1**。直後の全row/state観測で支払前の資金20,000を保持し、raw offset3だけが変化。その後、元A9/06と元cost tableで3,000を払い17,000となった。全武器nibbleと他115行は保存された。
- 非購入cleanupの別caseは、原choice/cleanupを通り、一度yield後に原opcode08でVM return stackをpopした。全row/stateは保存。window/menuの選択された状態値は意図した非表示/resetへ変わった。

## VM引数pointerとCPU PCは別

公開JSONの `vm_argument_pointer` は、原VMが保持する引数/継続pointerでありCPU PCでもopcode先頭でもない。

- 武器commit後: 現在opcode A9、引数pointer `0x800142D6`。対応する次opcode byteの場所は `0x800142D5`。
- cleanup yield後: 現在opcode08、引数pointer `0x80014300`、深さ1。opcode byteの場所は `0x800142FF`。
- cleanup再開後: 現在opcodeFE、引数pointer `0x80014004`、深さ0。synthetic callerの保存return位置は `0x80014003`。

CPU復帰は別途、9個のbootstrap breakpoint位置を独立デコードし、各checkpointでRAがその位置と一致、SP/GP/S0–S7/FPが所定値に復元されることを確認した。原VMの26 dispatch eventを、opcode・引数pointer・depth・case順まで照合した。

## コピー同一性・delay slot・配置

- 原EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- 最終fixture SHA-256: `0e870d7afa8b2a6bd54b438ad6ad03c6ef358892e6bb0d84e4756dd5b6166b00`
- 原23範囲、計8,058byteを読み取り照合。うち16 code範囲7,244byteはdelay slotを含め元と完全一致。
- A9/1C観測stop用のcopied-data cell変更だけを許した静的比較に合格。A9/1Eの元commit/候補切替はbootstrapのstoreから独立確認した。
- 46静的配置範囲の重なりなし。全非zero payload byteは明示された原slice、自作adapter、binding、script、bootstrapのいずれかに属する。
- 6人工RAM予約範囲はloaded payloadおよび互いと重ならない。これはfixture内配置の確認であり、実ゲームの空きRAM保証ではない。
- 自作bootstrapの8,312 storesと9回のnative VM呼出しを独立デコードし、人工row/state/guard初期値、dispatch選択、return checkpointを確認。元命令範囲へのbootstrap上書きなし。

8-byte候補全体の逆アセンブルは `jr ra`、delay slotの `addiu v0, zero, 0x6001`。記憶書込、stack操作、追加分岐はない。256組の自己作成register入力でもV0以外不変・RAへ復帰することをhost検査した。原VMで観測されたのは**success-flow継続**であり取消ではない。次のA9/1C本体はfixture用stopに置換されている。

## 全比較・guardの範囲

各9 checkpointで、3,480 raw bytes、64 currency-state bytes、raw/state各前後16byteの計64 guard bytesをすべて照合した。通貨の3byteだけを読んで合格にしたものではなく、原32-bit高部storeが接触する隣接bytesも64byte比較に含む。

さらに、使用VM return cell、前1/後2のguard cell、VM state/depth、CPU保存register、4KiB stack予約の上下2word guardを照合した。**4KiB全体や全VM stackの保存を主張していない。** 中間で書いて元に戻す動作や全RAM writeの不存在も、このcheckpoint比較だけでは証明しない。

## 人工adapterが弱める範囲

- 168-byte raw→effective bridgeは元robot/stat builderを代替し、9byteの武器nibbleと限定HP/ENをコピー、分類値を0へ設定する。元builderの全actor解決、能力構築、分類による関連row経路は検証されない。ID2を実際に探す元lookupとstoreは保持され、観測された。
- Sound hardwareは8-byte中立adapterへ戻す。原sound commandのVM戻り処理は通るが音声出力の検証ではない。
- Fadeは人工的に既idle。元fade commandのその分岐だけが対象で、実表示/fade進行は対象外。
- Choiceと非購入cleanupはsynthetic caller、人工選択状態から開始。top menuからの到達や購入から取消への安全なredirectを証明しない。
- 武器getter/加算consumer/preview/価格/段階表示の全除去、全menu入口除去、save/load、map/deployment、SFC側接続、whole-game completionはいずれも対象外。

## 検証器の負対照と修正確認

監査中に、旧検証器が空checkpointsとzip短縮で状態照合を飛ばせる点、空source/identity rangesやadapter/binding削除に弱い点を検出し、実装担当へ修正を依頼した。最終版はcheckpoint件数/順を要求し、hash-bound原本からfixture/manifest/Lua設定をメモリ内再構成して完全一致を要求する。独立期待値の本監査でも最終版を照合済み。

独立host suiteは**16 tests、通常とPython `-O`の双方で合格**。含む負対照は以下。

- 除外caseのraw全3,480箇所、state全64箇所、境界guard全64箇所をそれぞれ1bit変更して拒否
- 9 checkpointのCPU保存値108項目とguard45wordの改変を拒否
- 空/不足/重複/逆順checkpoint、source/identity範囲・adapter・binding等のmanifest改変を拒否
- 256 register patternの自作候補ABI、60組の24-bit算術、8,192組のnibble保存を検査
- 自作sentinelに対する同一path、hardlink、symlink、既存/壊れsymlink出力、誤source hashを拒否。既存出力ではemulator起動前に停止

実装担当の23 testsも通常/`-O`で再確認して合格。件数を追加のemulator caseとして数えていない。Pythonの安全検査は明示的例外を使い、`assert`削除で無効化されない。

builder/runner/verificationの既存出力拒否、source hashの前後一致、exclusive-createのhost出力を確認した。Lua observerのJSON書込自体は`w`であり、runnerの事前不存在確認に依存する。そのため、同一私有directoryへ別processが競合書込みする場合の原子的排他まで認定しない。

## 実行・配布の境界

監査者はemulatorを再実行していない。既存05の成功ログ、snapshot、hash-bound原sliceを読み、独立期待値と負対照を追加したため、同一のbounded CPU runを重複させる必要はなかった。source/snapshot監査は、新たな自然ゲーム実行でも、暗号学的な実行証明でもない。

元EXEは読取りのみで、監査の前後とtests完了後にSHA一致。新規download/install/retail BIOS/owner save読込なし。本監査の公開出力はsource code、hash・数値要約、test結果、本文のみ。原EXE、生成probe.exe、全RAM/row/state snapshot、runtime log、私有絶対pathを配布しない。

再監査例: `python audit_runtime.py <owned-exe> <private-final-runtime> --output <new-summary.json>`。入力を配布物へ同梱しない。host testsは `PS1_EXE` と `PS1_RUNTIME` で私有入力を指定できる。

配布allowlistはこのdirectoryの `SHA256SUMS` に列挙した8ファイルだけ。過去03の中間JSONとPython cacheは配布対象外。
