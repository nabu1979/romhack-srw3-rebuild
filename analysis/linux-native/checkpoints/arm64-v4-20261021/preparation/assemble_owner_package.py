#!/usr/bin/env python3
"""Fresh, explicit owner-only staging/ZIP; no execution, install, upload or update.
Run only after parent's remaining verification gate; requires --assemble-reviewed.
"""
import argparse, hashlib, json, pathlib, shutil, stat, zipfile

R = pathlib.Path(__file__).resolve().parents[2]
P = pathlib.Path(__file__).resolve().parent
STAGE = R/'private/SRW3_ARM64_v4_owner_trial_20261021'
ZIP = R/'private/SRW3_ARM64_v4_owner_trial_20261021.zip'
RESULT = R/'private/SRW3_ARM64_v4_owner_trial_20261021.package-result.json'
LIBS = {'libSDL2-2.0.so.0','libwebp.so.6','libz.so.1','libstdc++.so.6','libgcc_s.so.1'}
EMPTY = ['srw3/gamedata','srw3/saves','srw3/cache','srw3/logs','srw3/mods']
OWNER = 'd26a091977aab768b03010e47e16b332b91c6daf781a4707a19c2bfa33351918'
README = '''本人専用 SRW3 ARM64 v4 試用版（未完成）

この実行ファイルは本人所有のUI統合版から変換したゲームコードを含みます。
本人の私的利用専用です。公開配布・PortMaster公式収録用ではありません。
CHD、元BOOT、retail BIOS、セーブ、個人設定は同梱していません。

導入：必ず新しい専用フォルダに展開し、既存版を上書きしないでください。
PortMasterのports内に起動scriptとsrw3フォルダを同じ階層で配置します。
指定UI統合版のCHDをsrw3/gamedataに1つ置き、scriptを起動します。
初回・再起動時にsize/SHA256を照合します。不一致なら起動しません。
保存済み設定・カード・CHDは移動・削除しません。既存データの移行は別途確認が必要です。
初回は全画面、十字キー/左stickで方向、標準SDLの右face=○、下=×、左=□、上=△。
端末側印字と実際の対応は端末のmapping次第です。

ARM64 Linux、/lib/ld-linux-aarch64.so.1、glibc 2.29以上が必要です。
端末側の描画/音声driver、PortMaster control/helper環境が別途必要です。
SDL2/WebP/zlib/libstdc++/libgccの5本を同梱、OSのglibc/loaderは同梱しません。
端末compilerは不要です。未変換領域にinterpreter fallbackがあり完全AOTではありません。

実装範囲：認証された限定戦闘で□によるMAP表示・zero命中/反撃・所定撤退台詞継続を扱います。
未対応条件は元の戦闘経路へ戻します。全キャラ/機体/武器/SFC仕様の完成版ではありません。
ARMの確認はQEMU上の限定検証です。実機の描画・操作・性能・可聴音・campaign全体は未確認です。
音の確認は後回しです。テスト用debug版と、この診断TCP非起動版の結果は分けています。
診断用ARM版ではHP10/HP11それぞれ○と□の計4実行・2対照をQEMUで確認しました。
安定したMAP段階で選択17actorの資源/row hash、資金/EXP、action、VMと結果flags/damageが一致。
HP10は0/反撃446、HP11は1/反撃446。□のpool・metadata復元と元commitを確認しています。
ただし表示scratch差は残ります。全RAM/RNG一致、同epochの再arm、全戦闘対応はこの4実行の証明外です。
初期source_reject/cancelledや○側sequence_rejectのカウンタを0だったとは扱いません。
診断用ARM版の通常戦闘後、中断saveを作成し、別processのcold起動から通常のContinueを確認しました。
PSTを読み込まず6ターン・資金1000のMAPへ戻り、カーソル移動・phase menu・取消を確認しています。
選択actorの永続資源は一致。初回MAPのactor0一時byte差は操作後に一致しましたが、
撤退済みactor9の弾数rowはzero化して不一致です（原保存/読込経路に整合、動的writerの証明ではありません）。全raw状態一致とは呼びません。
環境中断runと操作harness失敗runは別記録であり、成功扱いしません。
初回setup/launcherは自作mockによる54件×通常/-Oの108実行が成功。実機動作の代わりではありません。
このowner版はscheduler到達・約75秒までのサンプル時点で待受なし・SIGTERM後exit0のsmokeのみを確認しています。
瞬間的な待受が一切なかったこと、通常controller終了、タイトル画像をこのsmokeから保証しません。
詳細はVERIFICATION.json参照。新しい試験結果は別途保存される場合があります。

更新：settings/input/keybinds、選択CHD、saves/cache/mods state、ユーザーmedia、未知ファイルを保持。
異なるgame.tomlを自動上書きしません。本packageは更新installerではありません。
既存第三者noticeはlicenses/bios/setupを参照。新たなゲーム利用許諾は付与しません。
'''

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def safe_name(n):
    p=pathlib.PurePosixPath(n)
    assert not p.is_absolute() and '..' not in p.parts and '\\' not in n
    assert n not in {'srw3/game.toml','srw3/selected-disc.path','srw3/settings.toml','srw3/input.ini','srw3/keybinds.ini'}
    assert p.suffix.lower() not in {'.chd','.pst','.mcd','.iso','.cue','.elf','.o','.a','.c','.cpp'}
    assert p.suffix.lower() != '.bin' or n=='srw3/bios/openbios.bin'
    assert not any(x in p.name for x in ('libc.so','libm.so','libdl.so','libpthread.so','ld-linux','libc-2.','ld-2.'))
    assert not n.startswith(('srw3/saves/','srw3/cache/','srw3/logs/','srw3/gamedata/'))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--assemble-reviewed',action='store_true',required=True)
    ap.parse_args()
    assert not any(p.exists() or p.is_symlink() for p in (STAGE,ZIP,RESULT)), 'Fresh outputs required; do not overwrite prior trial'
    inputs=json.loads((P/'OWNER_PACKAGE_INPUTS.json').read_text());assert inputs['owner_sha256']==OWNER
    audit=json.loads((R/'private/arm64-v4-owner-build/ELF_AUDIT.json').read_text())
    smoke=json.loads((R/'private/arm-owner-smoke-2/RESULT.json').read_text())
    tests=json.loads((R/'private/arm64-v4-tooling/CANDIDATE_TESTS.json').read_text())
    pairs=json.loads((P/'ARM_PAIRS.json').read_text())
    setup_qa=json.loads((R/'private/arm64-v4-package-setup-qa/RESULT.json').read_text())
    cold=json.loads((P/'ARM_SAVE_COLD.json').read_text())
    assert cold['schema']=='arm64-v4-suspend-cold-continue-v1'
    assert cold['status']=='verified_bounded_UI_and_persistent_fields_with_raw_differences_retained'
    assert cold['ui']['continue_selected'] and cold['ui']['map_controls_verified']
    assert cold['ui']['turn_ui']==6 and cold['ui']['money_ui']==1000
    for route in ('save','cold'):
        trial=cold['runs'][route]
        assert trial['runtime_exit']==trial['launcher_exit']==0
        assert trial['launch']['binary_sha256']=='4d09adebc0d10c71f6b94517568691a63abc610545bfab17be85a46eb7c50d96'
        assert trial['preservation']['binary_unchanged']
    assert cold['runs']['cold']['load_count']==0 and cold['runs']['cold']['launch']['no_auto_pst_load']
    assert cold['runs']['cold']['preservation']['seed_unchanged']
    assert cold['runs']['save']['card_sha256']==cold['runs']['cold']['card_sha256']
    for k in ('money','money_aggregate','experience_aggregate','action_resource_byte'):assert cold['equal'][k] is True
    assert all(cold['equal']['actor_persistent_fields_except_ammo_and_rawactor'].values())
    assert all(cold['equal']['saved_to_continued_actor_fields_except_ammo'].values())
    assert cold['equal']['ammo_rows']['9'] is False
    assert all(v is True for k,v in cold['equal']['ammo_rows'].items() if k!='9')
    assert not cold['raw_actor_differences_retained']['saved->continued']
    cold_summary={k:cold[k] for k in ('status','equal','raw_actor_differences_retained','ui','prior_attempts','limits')}
    cold_summary['runs']={route:{k:v for k,v in trial.items() if k!='launch'} for route,trial in cold['runs'].items()}

    assert pairs['schema']=='arm64-v4-bounded-pairs-v1' and set(pairs['pairs'])=={'10','11'}
    assert setup_qa['test_executions_total']==108 and setup_qa['all_input_and_reference_hashes_unchanged']
    assert all(x['returncode']==0 and x['unittest_ok'] and x['skips']==0 for x in setup_qa['runs'])
    pair_summary={}
    for hp,pair in pairs['pairs'].items():
        required_equal={'actors','action_resource_byte','money','money_aggregate','experience_aggregate','current_participants','selected_actions','vm','result_flags_damage'}
        assert required_equal.issubset(pair['equal']) and all(pair['equal'][k] is True for k in required_equal)
        assert all(v is True for k,v in pair['equal'].items() if k!='result_records')
        assert pair['equal']['result_records'] is False and pair['result_scratch_difference_retained']
        pair_summary[hp]={'equal':pair['equal'],'result_scratch_difference_retained':True,'runs':{}}
        for route in ('normal','square'):
            trial=pair[route]
            assert trial['binary_sha256']=='4d09adebc0d10c71f6b94517568691a63abc610545bfab17be85a46eb7c50d96'
            assert trial['runtime_exit']==trial['launcher_exit']==0 and not trial['non_none_token_failures']
            pair_summary[hp]['runs'][route]={k:v for k,v in trial.items() if k!='metrics'}
    assert audit['binary_sha256']==smoke['binary_sha256']==OWNER
    assert audit['architecture']=='AArch64' and not any(x['rpaths'] for x in audit['closure'])
    assert smoke['smoke_completed'] and smoke['observed_no_tcp_listener'] and smoke['returncode']==0 and smoke['binary_unchanged']
    assert tests['exit']==0 and tests['architecture']=='aarch64'
    assert {pathlib.PurePosixPath(n).name for n in inputs['files'] if n.startswith('srw3/libs/')}==LIBS
    closure={str((R/x['path']).resolve()):x['sha256'] for x in audit['closure']}
    for n,v in inputs['files'].items():
        if n.startswith('srw3/libs/'):
            assert closure[str((R/v['source']).resolve())]==v['sha256'], 'Packaged application library must match owner ELF audit closure'
    companions=json.loads((R/'private/arm64-v4-owner-build/COMPANION_FILES.json').read_text())
    for n,s in companions.items():assert inputs['files']['srw3/'+n]['sha256']==s
    execution_hash=inputs['files']['srw3/srw3-runtime.execution.json']['sha256']
    assert execution_hash==inputs['files']['srw3/psx_execution/SRW3_UI_Native_Prototype/manifest.json']['sha256']
    assert execution_hash==companions['psx_execution/SRW3_UI_Native_Prototype/manifest.json']
    before={}
    for dst,v in inputs['files'].items():
        safe_name(dst);src=pathlib.Path(v['source']);src=src if src.is_absolute() else R/src
        assert src.is_file() and not src.is_symlink() and sha(src)==v['sha256'] and src.stat().st_size==v['bytes']
        before[str(src)]=v['sha256']
    assert inputs['files']['srw3/srw3-runtime']['sha256']==OWNER
    # Reference body hashes are additionally anchored to the GitHub-readback manifest.
    refs=json.loads((R/'private/arm64-v4-package-reference/REFERENCE_MANIFEST.json').read_text())
    assert refs['ref']==inputs['reference_commit']
    for v in inputs['files'].values():
        prefix='private/arm64-v4-package-reference/'
        if v['source'].startswith(prefix): assert refs['files'][v['source'][len(prefix):]]['sha256']==v['sha256']
    STAGE.mkdir()
    for dst,v in inputs['files'].items():
        src=pathlib.Path(v['source']);src=src if src.is_absolute() else R/src
        out=STAGE/dst;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,out);out.chmod(v['mode'])
    for n in EMPTY:(STAGE/n).mkdir(parents=True,exist_ok=True)
    (STAGE/'srw3/mods/state.toml').write_text('format_version = 2\n')
    (STAGE/'はじめに.txt').write_text(README)
    verification={'owner_binary_sha256':OWNER,'owner_no_listener_smoke':smoke,'arm_pure_tests':tests,
                  'runtime_tests_same_binary':False,'arm_diagnostic_pair_summary':pair_summary,
                  'arm_pair_evidence_sha256':sha(P/'ARM_PAIRS.json'),'arm_pair_limits':pairs['notes'],
                  'setup_qa':setup_qa,'cold_continue_summary':cold_summary,'cold_continue_evidence_sha256':sha(P/'ARM_SAVE_COLD.json'),
                  'physical_device_tested':False,'audible_audio_tested':False,
                  'full_campaign_or_all_combat_conditions_tested':False,'qemu_is_not_hardware_proof':True}
    (STAGE/'VERIFICATION.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
    provenance={k:v for k,v in inputs['files'].items() if '/licenses/' in k or k.endswith('LICENSE')}
    (STAGE/'LICENSE_PROVENANCE.json').write_text(json.dumps({'files':provenance,'scope':inputs['notice_scope']},indent=2)+'\n')
    manifest={'status':'owner-only private incomplete trial','binary_sha256':OWNER,'public_release':False,
              'preserve_player_state':True,'fresh_install_only':True,'files':{}}
    for p in sorted(STAGE.rglob('*')):
        assert not p.is_symlink()
        if p.is_file():
            n=p.relative_to(STAGE).as_posix();safe_name(n)
            manifest['files'][n]={'sha256':sha(p),'bytes':p.stat().st_size,'mode':stat.S_IMODE(p.stat().st_mode)}
    (STAGE/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    expected={p.relative_to(STAGE).as_posix() for p in STAGE.rglob('*') if p.is_file()}
    allowed=set(inputs['files'])|{'srw3/mods/state.toml','はじめに.txt','VERIFICATION.json','LICENSE_PROVENANCE.json','MANIFEST.json'}
    assert expected==allowed
    with zipfile.ZipFile(ZIP,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(STAGE.rglob('*')):z.write(p,p.relative_to(STAGE).as_posix())
    with zipfile.ZipFile(ZIP) as z:
        assert z.testzip() is None
        assert {i.filename for i in z.infolist() if not i.is_dir()}==allowed
        for n in allowed:
            safe_name(n);assert z.read(n)==(STAGE/n).read_bytes()
        assert len(z.namelist())==len(set(z.namelist()))
    assert all(sha(pathlib.Path(p))==s for p,s in before.items())
    result={'archive':str(ZIP.relative_to(R)),'bytes':ZIP.stat().st_size,'sha256':sha(ZIP),'file_count':len(allowed),
            'all_input_hashes_unchanged':True,'archive_readback_all_bytes_and_crc':True,'uploaded':False,'runtime_executed_by_packager':False}
    RESULT.write_text(json.dumps(result,indent=2)+'\n');assert json.loads(RESULT.read_text())==result
    print(json.dumps(result))

if __name__=='__main__':main()
