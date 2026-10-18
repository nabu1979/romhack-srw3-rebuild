# SFC-owned normal result packet

2026-10-18。明示されたneutral通常攻撃入力とRNG stateから、SFCの当否・自然critical・ordinary finalを順に呼び、PS1結果record用flagsを作る自作C++17の純bridge。ゲームRAM、policy選択、武器AI、native hook、HP/EN/ammo commit、保存I/Oは持たない。製品runtimeには未接続。

## Contract

- unknown profileは拒否。coreは0..10200、current HPは0..65535、contextはPS1 bit0だけの0/1を受ける。以前のhit/critical/kill/action flagsを受け継がない。
- resolution入力は既存SFC kernelが全field検証する。明示neutral declarationはcallerの申告であり、liveの資格証明ではない。
- normal攻撃のみ。防御・回避・link・特殊能力の許可を追加しない。SFC heat4000はkernel既存契約の範囲で扱う。
- RNGはlocal copyで進め、final算術とpacket作成が成功した場合だけRNG/outputを公開する。失敗時は双方不変。thread-safe atomicではない。
- PS1 flagsはcontext bit0、hit2、natural-critical4、lethal8だけを意味から構築。heat単独でcritical4は立てず、SFC reference flag整数をコピーしない。missで旧killを残さない。
- final算術は既存sfc_reference::evaluate_resolved_ordinaryの一回呼出しに委譲。coreはmissでも明示必須とし、架空の未算出値を補わない。
- これは一方向packet。二方向の事前admission、counter取消時のdraw順、保存復帰、CPS continuation、PS1特殊処理bypassは別のexchange owner/native adapterの責任。

## Tests

run_tests.sh: native O0/O2/ASan+UBSan各156,829 checks。11,200人工入力組合せを既存kernelとfinalの直接合成へ照合し、literal zero-ringの自然critical／heat／miss／threshold256／context1、全trace field一致、7種の拒否時RNG/output不変を検査。構成接続の試験であり独立SFC原命令の再測定ではない。

同じsourceをDebian GCC14.2でaarch64へbuildしQEMU user10.0.13で同件数PASS。実機速度・gameplay・PortMaster配布ABIの証明ではない。ゲームデータを読まない。

別executableではfinalizerを失敗するtest doubleに置換し、実kernelで2draw消費した後の依存先失敗でもcaller RNG/output全体が不変と確認。native3構成とARMともPASS。独立read-only reviewでmust-fixなし、指摘されたtest補強を実施した。
