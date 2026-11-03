# 配布版と保存先

## 現行完成版：v1.2

2026-11-03に本人が完成品として受領済み。

- CHD：`SRW3_MOD_v1.2.chd`、347,582,245 bytes
- SHA256：`ec062e4f0f8fa2f0b4592221547a59888e05bdfe4f66eb5acb73b1a137309963`
- [v1.2フォルダ](https://drive.google.com/drive/folders/1BWurew1XA8cSIKq3vFNS8CYTYJoA94qD)：CHD入り4分割ZIP、修正source ZIP、説明書・検証資料の12file
- [ファイルごとのリンク・サイズ・hash・読戻し](analysis/ps1-ui/battle-skip/f-style-unification/DISTRIBUTION.json)
- [本人受入](analysis/ps1-ui/battle-skip/f-style-unification/USER_VERIFICATION.json)／[再現手順](analysis/ps1-ui/battle-skip/f-style-unification/README.md)

`TEST`や試用という配布時の名称は変更していません。source ZIPは実装commit `fe329de777496d3489fe803b42f7347448713ac8` の修正sourceと再現依存126fileです。展開後のcore/wrapper再生成一致、12fileの全byte再取得・結合ZIP CRC・CHD hashを確認済みです。

## 旧受入版

| 版 | CHD SHA256 | 根拠 |
|---|---|---|
| v1.1（2026-10-26） | `380300d65bb1a9bcff7daa3ef6ec20adb5ed89e10782ca8ef852bd822979b031` | [索引cache・本人確認・4part](analysis/ps1-ui/episode-title/index-cache-repeat/README.md) |
| 2026-10-25完成版 | `bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170` | [原画像経路の媒体と検証](analysis/ps1-ui/expanded-ram-cache/image-bypass-diagnostic/README.md) |

旧完成版は`SRW3_UI_20261025_CHD8M_image_original_diagnostic_v1.chd`、347,581,003 bytes。`diagnostic`は生成時の名前です。旧版の受入・測定を別版の検証へ流用しません。

## Driveの構成

[agent-work](https://drive.google.com/drive/folders/1mjj6F28widdM55wI1l_3lDpgJW2uImFR)の62項目は、2026-11-03に次の8サブフォルダへ整理済みです。ファイルID・共有範囲・内容は変えていません。

1. 完成受入版v1.2（12件）
2. 旧完成受入版v1.1（4件）
3. CHD8M診断版20261025（4件）
4. 旧試用build：Android／PortMaster／native（4件）
5. 解析backup・検証checkpoint（14件）
6. UI試用版20261013（6件）
7. オープニング試用patch20261012（3件）
8. 描画確認・画像・動画（15項目、既存画像subfolderを含む）

各過去の配布記録にある保存時点のparent IDは当時の記録です。直接fileリンクはそのまま利用できます。

## 過去の削除記録（2026-10-25時点）

次の13件は当時の整理で不在を確認しました。現在のdownload候補ではありません。

- `SRW3_CHD8M_music_original_diagnostic_20261025_v1.zip.001`〜`.004`
- `SRW3_CHD8M_Kai_CRC_image_face_music_resident_20261025_v3.zip.001`〜`.004`
- `SRW3_CHD8M_skip_prologue6x_v2.zip.001`〜`.004`
- `SRW3_ARM64_v4_owner_trial_20261021.zip`

当時削除が拒否された5件（`SRW3_UI_native_aarch64_private_trial_20261018.zip`と`SRW3_CHD8M_music_chunk_cache_20261025_v1.zip.001`〜`.004`）は残存確認で終了しました。存在を採用推奨と読み替えません。source・recipe・検証結果は削除していません。この文書整理に伴う新たなDrive削除はありません。
