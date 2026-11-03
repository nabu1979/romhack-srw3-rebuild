# 第3次：F方式の戦闘結果表示（v1.2 完成・本人受入済み）

2026-11-03 JST。基準は本人動作確認済み v1.1、repo `6f8c633f5d7e9edb1cf815f1d03f5bf0807ceb45`。新要求は Slack `D0CB4KXATJS / 1792643599.787599 / 1793659471.194839`、main反映・既存Driveへの新規保存承認は `1793659910.126839`。旧完成版と v1.1 は保持する。静的／命令モデル／媒体検証の記録と、今回の本人受入報告を区別する。

## 本人受入・停止

2026-11-03、本人から「確認した。完成品として受領するのでrepo更新してね」との報告を受け、v1.2を完成品として受入済みにしました。具体的な試験場面・全MAP／全分類の網羅・Fとのフレーム単位比較や性能測定は報告されていないため、推測しません。コード・配布済みCHD・4分割ZIP・source ZIP・hashは変更せず、追加調査・実装は停止します。 [発言・対象媒体の記録](USER_VERIFICATION.json)。生成時の試用／TEST名称と配布済み資料は履歴としてそのまま保持する。

## 実コードで確認した差分

- 第3次は通常経路で既に BGM準備 `80011CDD:60/06` → queue完了待ち `80011CDF:60/05` → 数値確認UI `80011D16:53/00/0A` → player `80011DCA:52/00` / enemy `80011D55:51/01`。無条件な準備処理の移設はしない。
- 移動前 `11372`・移動後 `1128A`・敵 `173AC` は `11BA5` へ入り、通常属性は `11CCD` へ集約。同曲＋readyなら `800DC1E4..1FC` で要求を省く。取消はMAP曲復帰 `60/0F→60/05`、敵の武器／回避／防御再選択は `89/02→11D80 UI→11D45 menu`。特殊属性の別枝を通常処理へ押し込まない。
- 原計算 `11E4F:89/04`、スキップ分岐 `11E51:D0/02`、通常演出 `11E5C→183EC`、原MAP再構成 `11E61→1385E`、原確定 `11EEE:89/05` を維持。共有後処理・撤退会話と、既存のprompt/depth/return-prefix所有検証も維持する。
- F current revision `1c85e09cc2921533a2862e0a8ee80497687b5551` と比較。数字script182B・ゲージscript162Bは原バイト完全一致、描画位置は双方1/8px。原script・元rendererをそのまま利用し、NEW独自の座標変換や枠先行対策は追加しない。
- 数字・ゲージの画素／寸法／anchorも同じ。差はdescriptorのpalette16→13と3色のwhite FFBD→FFFF。v1.1私有metadataから15bytesを正規化し、独立比較したFmetadata SHAへ一致させる。ROM素材をrepoへ収録しない。

## 受入済みv1.2の変更

1. MISSを表示対象に含め、Fと同じ3×5文字＋影の46描画片、既存数字atlasの白／黒の線を使う。45更新の私有scriptとnative完了signalで表示する。命中0は「0」でありMISSにしない。
2. 命中0の旧専用script/SE15をやめ、Fと同じ通常数字rootへ接続する。
3. 正ダメージは既存のゲージsignal2 → 次更新に数字 → signal1 → palette終了 →10更新＋task/queue退役、という同期を維持する。単純な同時起動や順次表示へ置換しない。
4. MISS descriptor644Bを含め、task pool2560B・palette2面・raw記録・結果・globalを所有期間内で保存／検査／復元する。非対応分類は原経路へ戻す。active状態の所有破綻は結果を捏造して確定せず待機する。

## メモリ／既存改修の保持

- SKIP.BINは65536Bのまま。既存display予約8192B内の6748Bだけを差し替え、admission/commit/window adapterの行先を更新する。30個の公開hookは全件不変更。
- `80204000..8020430E` は廃止された旧display state内のFmetadata。旧metadata `80206000` は保持。
- 新state `80220000..80221200`（4608B）は既存cache metadata、音楽pool `80300000..80800000`、原lowRAM/stack/heapと別領域。初期化 `80201B00` は既存initを一度呼び、新stateをzero化してからhookを公開する。
- 独立命令モデルで旧initと新initを比較し、旧cache領域の同一、新stateだけのclear、隣接領域・callee-saved/SP/RAの保持を検査する。
- 旧display source/recipeは変更せず、本directoryへ新実装を分離。音楽cache、索引cache、タイトル、プロローグ、会話UI、原計算・資源・報酬・シナリオは保持する。

## 再現と検証

私有作業領域へ v1.1 の `SLPS_025.30`、`SRW3MOD.EXE`、`SKIP.BIN` をISOから取り出す。各SHAをbuilderが固定照合し、旧wrapperのbyte-identical再生成を要求する。Fゲーム素材は不要（独立比較済みの正規化だけを行う）。

```sh
python build_component.py --files /path/private/v11-files --out /path/private/component-v12
python test_structure.py
python test_native_model.py
python test_f_contract.py
python test_component.py --files /path/private/v11-files --candidate /path/private/component-v12
python build_media.py --track1 '/path/private/v11 (Track 1).bin' --track2 '/path/private/v11 (Track 2).bin' --files /path/private/v11-files --component /path/private/component-v12 --out /path/private/media-v12
```

`STATIC_VERIFICATION.json` は原バイト比較、`BUILD.json` はcomponent、`MEDIA.json` は全sector/readback/独立EDC-ECC/逆復元の記録。原BOOT、ISO entry、audio Track2、変更allowlist外全sectorが同じ。私有媒体・原素材・save・rawRAMはGitへ保存しない。

## 試用時に提示した確認項目（項目別結果は未報告）

対応DuckStationの8 MiB RAM設定でcold boot。旧savestateは使用しない。通常攻撃・移動後・敵反撃／防御／回避、命中／MISS／0／撃破／連続戦闘、取消・武器再選択、通常演出と終了後イベントを確認する。確認画面から直ちに入力可能か、Fと同じ位置・字体・色・減少速度・同期・消え方か、元の資源・報酬・撤退会話・シナリオが維持されるかを確認する。実時間・全MAP・実画面一致はこの静的検証だけで合格扱いにしない。

## 保存済み成果物

2026-11-03、本人承認済みの既存非公開Driveへ、試用CHDの4分割ZIPとsource ZIP・説明・検証資料を新規保存しました。[保存先／各file名・hash・再取得検証](DISTRIBUTION.json)。全12fileを再取得して全byte一致、共有範囲不変更・旧版保持を確認済みです。外部資料名には識別用`SRW3_v1.2_`prefixが付きます（内容はmanifestの元名と同一）。source ZIPはcommit `fe329de777496d3489fe803b42f7347448713ac8` の修正source＋再現依存126fileで、展開後の再buildで同じcore/wrapperを確認しました。

F原EXEについても[準備順の直接比較](PREPARATION_VERIFICATION.json)を補強しました。実装・媒体の変更はありません。本人受入は上記のとおり完了しました。追加の独立実画面検証や個別試験結果を示すものではありません。

現在の保存先は[完成受入版v1.2フォルダ](https://drive.google.com/drive/folders/1BWurew1XA8cSIKq3vFNS8CYTYJoA94qD)です。Drive整理後もfile ID・内容・hashは不変です。[配布版索引](../../../../DISTRIBUTION_STATUS.md)。
