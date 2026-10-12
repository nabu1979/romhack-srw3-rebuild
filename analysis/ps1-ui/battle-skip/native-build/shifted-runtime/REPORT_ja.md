# 再配置版の実行診断と未完了点

2026-10-12 UTC。[offline再配置](../shifted-layout/public/README_ja.md)のbuild-03を固定Redux/OpenBIOSで自然起動し、同じ有限経路を2回確認した。両回とも最初のmap前の9095更新、5,133,702,942 cyclesで原TIM identifier読取りを実行前停止。101入力pinは不変、native戦闘の○／□比較は0回。

## 確認済み

- 既知decoder出力との380 B書込み衝突は、新配置との区間上は解消。媒体は旧版との差3sectorのみ、原BOOT・既存素材は保持。
- 原PC `80107AD8` が新owner先頭 `801F6180` を4 B読もうとした。読取り前のv1は3、対象wordは自作code先頭 `27BDFFC0`、RAは `80107790`。読取りを許可して続行していない。
- 既存のbounded展開結果には10個のTIMがあり、block長で176,512 Bを全て消費。次header候補と上記EAが一致する。これだけでは無効header時の全戻り分岐・caller継続の同等性は保証できない。
- 実行済み36,719 native returnsではABI差分0。75件のk0更新は固定BIOSの個別saved-EPC／load／return証拠を満たした。未知IRQや一般的なGPR差分を免除する規則ではない。
- 実行前host検査は151 handles、2 listenersをGC後に保持。旧／新owner、4 IRQ正例＋18負例、未分類Readのcapture後拒否・load先不変、強制cap停止を0 guest cyclesで確認した。ゲーム動作の代替証拠ではない。

## 中断理由と再開条件

残るTIM parserの不一致header時の戻り分岐・直接caller・既存capture対応をread-onlyで調査中、環境側から `This content was flagged for possible cybersecurity risk.` が返り、その解析処理が終了した。具体的に問題とされたtool callや内容、案件別approval IDは返っていない。許可されたゲーム改造のどの操作が検出対象となったかは不明。

応答には一般的な追加アクセス申請案内があるが、このゲーム解析の既存承認を提示してそのまま再開する専用手順は示されていない。文言を変えた再試行、別の処理担当・経路への置換、未知Readの許可は行わず、同解析とその後の実行を停止した。完了済みsource・集約の保存だけを独立して閉じる。

新配置は採用保留。新たなwriter衝突と断定せず、無害な終端probeとも未認定とする。正式に再開できた場合の技術的残件は、既取得captureからこの1 readerの有効参照範囲とcaller継続を確定すること。その判定なしに反撃prompt到達やnative○／□比較へ進まない。

## sourceと証拠

source/は診断に使った自作sourceの凍結版で、private config・原input・raw RAM・snapshot・個別dynamic traceを含まない。Python構文と全source hashは確認済み。従来の作業配置、指定版runtime、提供済みprivate入力とcaptureが必要であり、repoだけでゲーム実行や解析を再現できるという意味ではない。過去のPREPARATIONコメントはsource当時の表記で、最新の実行範囲は本記録が優先する。

strict IRQ分類、manifest依存owner、whole-current-battle RNG列とVM/CD/pointer境界の比較はsourceへ反映済み。ただし戦闘branch自体が未到達のため、比較機能の存在を実戦成功とは数えない。起動を約6.974 guest秒遅くするwrapperは引き続き製品搬入には不採用。
