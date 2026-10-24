# v17 継続・ゲーム内保存・cold Continue 回帰

2026-10-24。x86 内部候補 v17 の既存機能確認。新しい戦闘カテゴリ／ソース変更はない。

## 確認結果

- run241 は初回の管理済み入力を一度だけロードし、致死表示・撤退台詞後に次の通常防御戦へ進み、再び □ を実行。元 commit 2 回、前 token completed 1、timeline 1、sequence rejection 0、token failure なし。renderer pool／metadata 復元各 2 回。source rejection／cancellation の非ゼロ値は JSON に残す。
- 再ロードせず MAP に戻り、通常セーブ UI で専用の空カードへシステムデータを作成。画像で「セーブ終了しました。ゲームを続けますか？」を独立確認。
- run242 は同じ v17 バイナリを新規起動し、終了済み run241 のカードコピーだけを利用。全実制御記録に PST load や protocol override はなく、通常タイトルのコンティニューから MAP に戻った。
- 続いて通常カーソル操作・フェーズメニュー・キャンセルを確認。メニュー画像はターン 3／資金 1000。最初の MAP と操作後 MAP はともに VM 80010D03、depth 0。
- 保存前後のカードは保持され、コピー先も終了時に seed と一致。両 runtime exit 0。ただし quit 応答は両方 false であり、正常応答とは記載しない。

## 保存／復帰の比較

PST 内容から既存 JSON を独立再計算し、選択 11 actor の HP／EN／pilot 等の意味フィールド、raw robot／pilot、金・EXP・行動資源の一致を確認。

- [RUNTIME_SUMMARY.json](RUNTIME_SUMMARY.json)：保存後 → cold 起動後の操作・キャンセル完了 MAP。actor row の差はない。撤退済み HP 0 行の ammo 領域が 0 へ変わる差が 1 件あるため、raw actor metrics equality は **false** のまま。
- private に保持した中間照合：保存後 → Continue 直後 MAP。上記 ammo 差に加え、選択 actor の offset 3／xor 2 の blink 差が 1 件ある。後の通常操作後にはこの actor row 差は解消。

これらは既存の blink／撤退行の保存省略に整合する限定分類であり、今回あらためて writer を動的証明したとは主張しない。未知の差は 0 件。戦闘参加者・action・result scratch は cold startup を越える永続一致条件にしていない。

## 限界

全 RAM、RNG、全 campaign、実機、音声の同等性は未証明。今回の cold run は PST load なしを実記録で確認したが、旧 launcher の任意入力に対する protocol override 防止まで保証しない。元計算・全資源処理・commit は従来どおり。個別 actor 値、入力／状態／カード hash、ゲームデータはこの記録に含めない。

集計スクリプトは private/collect_post_v17_regression.py。通常成功の追加通知や新パッケージ作成を要求するものではない。
