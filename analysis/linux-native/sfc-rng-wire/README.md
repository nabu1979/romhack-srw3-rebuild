# SFC RNG algorithm-state wire codec

2026-10-18。SFCの64個のu16 ringと偶数byte pointerを、CPU/ABIに依存しない160byteへ変換する自作C++17部品。ファイル保存、game RAM、初期seed選択、runtime接続は含まない。

## Format v1

全整数はlittle-endian。native構造体のpadding、bool、optional、host pointerをコピーしない。

| byte offset | length | value |
| --- | ---: | --- |
| 0 | 8 | ASCII SRW3RNG followed by zero |
| 8 | 2 | wire version 1 |
| 10 | 2 | header size 32 |
| 12 | 4 | total size 160 |
| 16 | 4 | algorithm 1: 64-u16 XOR ring, byte taps 0x6e / 0x30 |
| 20 | 4 | byte pointer, even 0..126 |
| 24 | 8 | reserved zero |
| 32 | 128 | words 0..63 as LE u16 |

algorithm IDは乱数更新式の識別であり、通常戦闘profileやPSX codegen ABI、PST保存形式versionの代用ではない。このheaderだけで戦闘条件がordinary/neutralであるとは認定しない。

encodeはinvalid pointer時、出力byte全体を変更しない。decodeはnull、サイズ違い、magic/version/header/total/algorithm違い、invalid pointer、reserved非zeroを拒否し、destinationを一切変更しない。全検査とlocal decodeの後に値を公開する。並行thread間のatomic transactionを保証する意味ではない。

外部bufferはlength=160のとき呼出側が160byte分を読めることが前提。異なるlengthはbufferを読む前に拒否する。pointerのmask修正、壊れたstateからのseed再生成はしない。全zero ringは型として有効なので拒否しないが、新campaignの初期値として選んだものではない。

## 境界

- このcodecはring stateのみ。初期化済み/provenance、game/profile/mapping identity、exchange token、未公開/公開済みpacket、draw ownershipは外側の保存契約で保持する必要がある。
- ゲーム保存、savestate、rewind、既存PS1カード移行が実装済みという成果ではない。既存カードにはこのstateがなく、任意のseedを補う実装はしない。
- checksumや認証は含まない。ヘッダを保ったring byteの変更は別の有効stateとしてdecodeされる。整合性検査・入力identity・保存のdurabilityはcontainer層の責任。
- 同じversionでも別のgame/mappingへ流用してよいという契約ではない。unknown version/algorithmは明示的に拒否する。
- immutable sourceは [resolution kernel](../sfc-resolution-kernel/README.md)、reset入口のsource-backed条件は [seed contract](../sfc-seed-contract/README.md)。

## 検証

`sh run_tests.sh` でnative O0 / O2 / ASan+UBSanを実行。LeakSanitizerのみ環境のptrace制約のため無効。

各16,785,262 checks。全65536 word値×64位置の4,194,304 roundtrip、全固定header bit反転、全短縮length、実1byte buffer、非整列buffer、過長/null、pointer0..1023および上位bit異常、独立magic定数と既知LE値、拒否時object全体不変、実kernelを512回進めながらserialize/restore後の継続一致を検査。全zero stateも往復する。

同じsourceをDebian GCC14.2.0-19cross1でaarch64 O2 buildし、QEMU user10.0.13で検証する。ARM実機の保存動作、速度、ゲームの乱数列一致を表す試験ではない。結果はvalidation.jsonとlogsを参照。
