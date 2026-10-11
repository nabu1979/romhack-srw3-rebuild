# 原VMのflag68書込み検査

元PS1 EXEのinterpreter `80069AAC`、D0 dispatcher、flag setter/getterをそのまま使い、自作scriptを6ケース実行。6/6 PASS。OpenBIOSを用いた既存Redux interpreter、1CPU、2GiB address-space、60秒timeout。

- indices67/68/69を指定し、MSB-first bit indexingを照合
- flag68ではstate+A8の08だけが立ち、getterは8を返す
- 同じbyteの既存bitと、他255bytesが不変
- yield後のscript pointer、next opcode、step counterを照合
- 原ゲームpayloadと原entryはそれぞれ「無改変」「未実行」

既存helper fixtureと同様、`private/` の派生EXE・runtime state等は公開しない。`results/probe-manifest.json` は元/派生hashと数値条件のみ。

```sh
python build_probe.py /path/to/owned_exact_boot.exe private
python run_probe.py --redux-root /path/to/existing/redux/squashfs-root
```

古いresultがあるとrunnerは停止する。再実行は作業コピーを使い、古いresultを別名で保持する。新softwareの自動導入はしない。

これだけでは実scenarioのentry選択・待機解除・ゲーム進行・改造menu購入操作は検証しない。原menuが同じbitを使うことは別途の静的consumer確認。[flag68解析](../../ps1/flag68/REPORT.md)。
