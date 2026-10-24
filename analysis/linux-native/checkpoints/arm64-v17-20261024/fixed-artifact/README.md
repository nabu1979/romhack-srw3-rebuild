# v17 対応範囲付きスキップ版 — 固定成果

本人の「スキップまでできているならその時点のビルドを成果物として確定、その後に残りを実装」という2026-10-24の指示に従い、v17の自作ソース・検証済みx86/ARM実行物を版固定した。

既存private Driveの `agent-work` に **SRW3_skip_v17_fixed_20261024.zip** を新規保存。52,631,439 bytes、7member。取得し直してSHA256・CRC・全member内容を照合済み。旧v4 ZIPは上書きせず、既存の非共有設定を保持した。識別情報とhashは[DISTRIBUTION.json](DISTRIBUTION.json)。ソース正本はcommit `c660a3214e92d67bc97dac3e2e8493c330673faf`。

## 内容・使い方の境界

ARM64/x86内部検証binary2本、source/依存manifest、検証集約、範囲READMEのみ。ゲーム入力・BIOS・save・PST・raw RAM・画像/音声・生成C・依存ライブラリ実体は含めない。**ZIP単体で起動できるPortMaster配布版ではない**。承認済み私的入力とframework/依存を別途復元するための内部固定checkpoint。binaryは既存debug endpoint能力を持つので外部公開して起動しない。本人に試験を依頼しない。

通常正/critical・miss・命中0・非反撃/防御・単側/反撃致死・primary致死時のcounter HP-impact抑止を実装し、元計算/資源commitを保持する。特殊/link/未認証recipientや未対応後続は残る。全戦闘/全campaign/全project/実機完成とは呼ばず、固定成果保存後に残実装を続ける。

[ARM build/ABI](../preparation/README.md) ／ [ARM連続・保存/cold確認](../../../ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-arm-regression/README.md)

`assemble.py` は実行した自作レシピ。私的復元時は `private/freeze-v17/assemble.py` に配置し、同一sourceのbuild/検証/保存読戻しreceiptが揃っている場合のみ使う。fresh出力専用で旧ZIPを上書きしない。再構築した別binaryを同じ版のhashとして置換しない。
