# 解析の根拠と公開資料の扱い

## 正本

この比較の数値・address・命令経路の根拠は、所有者提供のhash固定されたSFC ROMとPS1単品版SLPS-02530のboot EXE。対象のbytes、caller/consumer、数式、限定エミュレータ実行の証拠は各resultに分けた。ゲーム本体や逆コンパイル全文は含めない。

## 探索に使った本人調査資料

- [SFCバイナリ改造wiki](https://w.atwiki.jp/kotan2132/pages/13.html): byteを変えて能力表示を観察した調査。アムロpointer、操縦/命中/攻撃/反応/SP、直感の対応が手元の少量sampleと一致した。ROM revision/hashが未記載のため、全内容を同一版の仕様とみなさない。画面ラベルの最終照合は未実施。
- [霜月信明の機体構造調査投稿、post565、2014-11-26](https://medaka.5ch.io/test/read.cgi/gameurawaza/1383096877): pointerとvariable recordの探索手掛かり。表終端の桁不足を含む記載があるため、今回使う範囲とconsumerを実ROMで独立確認した。
- [レトロゲームラボラトリー、反撃命令の自己解析、2025-09-06](https://www.retrogamelaboratory.com/2025/09/3_028625193.html) と [2025-09-01の記事](https://www.retrogamelaboratory.com/2025/09/3.html): 防御/回避の比較能力を直感/反応と異なって説明している。この記事だけでAIの正解を決めず、[原ROMのcounter-ai consumerと独立bsnes34件](sfc/counter-ai/REPORT_ja.md)でraw直感比較・strict不等号・HP切上げ境界を確認した。装甲350という固定値や集中補正込みという説明は、その局所routineには採用しない。
- [同作者の地形細分化案、2022-03-08](https://www.retrogamelaboratory.com/2022/03/4_8.html): SFC第3次のrating合算方式の手掛かり。記事内の第4次向け提案係数をSFC第3次の係数として転載しない。今回のSFC係数は実ROM lookupから読んだ。

## 未読・不採用

PS1 EcoHackの[作者配布一覧](https://uu.getuploader.com/kikerogaupl/index/1/date/5)にSLPS-02530向けv1.0aの表示があったが、ZIP本文は未取得。変更点・offset・patch形式を確認したとは扱わず、適用や実行もしていない。配布ページでアクセス拒否があったため、その経路の取得は停止した。

版識別や採取方法が分からない攻略表、Complete BoxやF/F完結編のaddressを、SLPS-02530の解析結果へ転用しない。公開資料は探索の手掛かりであり、今回の実命令照合の代用ではない。
