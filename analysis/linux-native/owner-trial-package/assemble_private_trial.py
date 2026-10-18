from pathlib import Path
import shutil,json,hashlib,zipfile,subprocess
b=Path.cwd();old=b/'private/owner-trial-stage001';r=b/'private/owner-trial-stage002';assert not r.exists();g=r/'srw3';g.mkdir(parents=True)
for n in ['assets','bios','licenses','libs','psx_execution']:shutil.copytree(old/'srw3'/n,g/n)
for n in ['srw3-runtime','srw3-runtime.execution.json']:shutil.copy2(old/'srw3'/n,g/n)
setup=g/'setup';setup.mkdir()
for n in ['first_run.sh','PRIVATE_NOTICE.txt']:shutil.copy2(b/'public/portmaster-first-run'/n,setup/n)
shutil.copytree(b/'public/portmaster-first-run/profile',setup/'profile')
shutil.copy2(b/'public/portmaster-first-run/launch_private.sh',r/'SRW3 Native Trial.sh');(r/'SRW3 Native Trial.sh').chmod(0o755)
for n in ['gamedata','mods','saves','cache','logs']:(g/n).mkdir()
(g/'mods/state.toml').write_text('format_version = 2\n')
readme=(old/'はじめに.txt').read_text().replace('十字キーで移動、Startで開始、ゲーム本来の決定・取消ボタンで操作します。端末ごとのボタン名は異なります。','十字キーまたは左スティックで移動、Startで開始します。標準の配置は右側のボタンが○（決定）、下側が×（取消）、左側が□、上側が△です。端末のボタンに印字された名前は異なる場合があります。初回は全画面表示で起動します。').replace('ゲームデータは同梱していません。','ディスクファイルは同梱していません。実行ファイルには、このUI統合版から変換したゲームコードが含まれるため、本人の私的利用に限って扱ってください。')
readme+='\n検証状況：ARM64命令の実行、既存検証版の固定戦闘・保存再開、初回設定・設定保持を確認済み。実機の画面・音声・コントローラー・性能は未確認です。この配布用版では診断TCP待受を起動しません。\n動作基盤：ARM64 Linux、/lib/ld-linux-aarch64.so.1、glibc 2.29以上と端末のSDL描画/音声ドライバが必要です。全機種への対応を保証するものではありません。\n'
(r/'はじめに.txt').write_text(readme)
manifest={'status':'private owner trial; not product-complete','no_CHD_included':True,'private_generated_game_code_included':True,'sfc_rules_complete':False,'animation_skip_complete':False,'physical_device_tested':False,'diagnostic_tcp_startup':False,'files':{str(p.relative_to(r)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in r.rglob('*') if p.is_file()}}
(r/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
z=b/'private/SRW3_UI_native_aarch64_private_trial_20261018.zip';assert not z.exists()
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as f:
 for p in sorted(r.rglob('*')):f.write(p,str(p.relative_to(r)))
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 names=set(f.namelist());assert not any(n.lower().endswith(('.chd','.bin','.pst','.mcd')) and n!='srw3/bios/openbios.bin' for n in names)
 assert not any(n in names for n in ['srw3/selected-disc.path','srw3/game.toml','srw3/settings.toml','srw3/input.ini'])
 for n,v in manifest['files'].items():assert hashlib.sha256(f.read(n)).hexdigest()==v['sha256']
report={'path':str(z),'bytes':z.stat().st_size,'sha256':hashlib.sha256(z.read_bytes()).hexdigest(),'archive_readback':'all files SHA256 matched; CRC passed','files':len(manifest['files']),'delivery':'not uploaded or sent'};(b/'private/owner-trial-package-validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
