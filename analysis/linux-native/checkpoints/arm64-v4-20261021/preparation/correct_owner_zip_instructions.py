from pathlib import Path
import zipfile,hashlib,json
p=Path(__file__).resolve().parent
src=p/'SRW3_ARM64_v4_owner_trial_20261021.zip'
out=p/'SRW3_ARM64_v4_owner_trial_20261021_instructions_corrected.zip'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(src.read_bytes())=='cd217c0a6ab8110b49680be7e7b12fa85d5bd820c552c3728b81c657722b61af'
assert not out.exists()
with zipfile.ZipFile(src) as z:
 assert z.testzip() is None
 payload={i.filename:z.read(i) for i in z.infolist()}
 old='導入：必ず新しい専用フォルダに展開し、既存版を上書きしないでください。\nPortMasterのports内に起動scriptとsrw3フォルダを同じ階層で配置します。\n指定UI統合版のCHDをsrw3/gamedataに1つ置き、scriptを起動します。'
 new='''導入：まずPCなどの空の作業フォルダへZIPを展開してください。
その作業フォルダごとportsへ入れるのではなく、展開された次の2項目を
端末のPortMaster用portsフォルダ直下へ、同じ階層になるように配置します。

ports/
├── SRW3 Native Trial.sh    ← 起動するファイル（空白を含むこの名前です）
└── srw3/
    ├── srw3-runtime
    ├── gamedata/          ← 指定UI統合版のCHDを1つ置く場所
    └── setup/
        └── first_run.sh   ← 内部の初回設定用。直接起動しません

既にports/srw3/またはports/SRW3 Native Trial.shがある場合は、ここで止めてください。
既存版への上書き・フォルダの結合・削除はしないでください。
既存セーブや設定を守るため、移行方法は別途確認してください。
同名の保存済みZIPも上書きせず、旧版を別の場所に保持してください。

指定UI統合版のCHDをports/srw3/gamedata/に1つ置きます。
端末のPortsメニュー等から「SRW3 Native Trial」を選びます。
起動スクリプトの実ファイル名は「SRW3 Native Trial.sh」です。
メニュー上の拡張子表示は端末により異なります。
srw3/setup/first_run.shはこの起動スクリプトが呼ぶため、手動起動は不要です。'''
 text=payload['はじめに.txt'].decode();assert text.count(old)==1
 payload['はじめに.txt']=text.replace(old,new).encode()
 manifest=json.loads(payload['MANIFEST.json'])
 for n,v in manifest['files'].items():
  v['sha256']=sha(payload[n]);v['bytes']=len(payload[n])
 payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as w:
  for i in z.infolist():w.writestr(i,payload[i.filename])
with zipfile.ZipFile(src) as a,zipfile.ZipFile(out) as b:
 assert b.testzip() is None and a.namelist()==b.namelist()
 diff=[n for n in a.namelist() if a.read(n)!=b.read(n)]
 assert set(diff)=={'はじめに.txt','MANIFEST.json'}
 for n,v in json.loads(b.read('MANIFEST.json'))['files'].items():
  assert len(b.read(n))==v['bytes'] and sha(b.read(n))==v['sha256']
 report={'original':str(src),'original_sha256':sha(src.read_bytes()),'corrected':str(out),'corrected_bytes':out.stat().st_size,'corrected_sha256':sha(out.read_bytes()),'changed_members':diff,'same_members':len(a.namelist())-len(diff),'CRC':'passed','manifest_all_hashes':'passed','original_preserved':True,'code_binary_assets_unchanged':True}
(p/'OWNER_ZIP_INSTRUCTIONS_CORRECTION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
