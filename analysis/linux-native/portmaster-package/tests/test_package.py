#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""All files, subprocesses and mocks are contained beneath this task directory."""
from unittest import mock
import copy, hashlib, importlib.util, io, json, os, pathlib, shutil, stat, subprocess, sys, tempfile, unittest, zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('package_tool', ROOT/'package_tool.py'); tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)
MOCK=b'''#!/bin/bash
# SRW3_SELF_AUTHORED_MOCK
printf '%s\\n' "$@" > "$MOCK_OUT/args.txt"
printf '%s\\n' "$PWD" > "$MOCK_OUT/cwd.txt"
printf '%s\\n' "$SDL_GAMECONTROLLERCONFIG" > "$MOCK_OUT/sdl.txt"
printf '%s\\n' "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "${APPIMAGE-unset}" > "$MOCK_OUT/env.txt"
if [[ ${MOCK_WAIT_HELPER:-0} == 1 ]]; then
    for ((i=0;i<100;i++)); do [[ -f "$MOCK_OUT/helper.txt" ]] && break; sleep 0.01; done
fi
printf 'runtime\\n' >> "$MOCK_OUT/events.txt"
printf 'save-from-mock\\n' > saves/mock-save.dat
printf 'cache-from-mock\\n' > cache/mock-cache.dat
exit "${MOCK_RC:-0}"
'''
CONTROL='''#!/bin/bash
printf 'control\\n' >> "$MOCK_OUT/events.txt"
CFW_NAME=mock
GPTOKEYB=''
get_controls() { printf 'controls\\n' >> "$MOCK_OUT/events.txt"; sdl_controllerconfig='mock guid,Mock Pad,a:b0,'; }
pm_platform_helper() { printf 'platform:%s\\n' "$1" >> "$MOCK_OUT/events.txt"; return "${MOCK_PLATFORM_RC:-0}"; }
pm_finish() { printf 'finish\\n' >> "$MOCK_OUT/events.txt"; }
pm_message() { printf 'message:%s\\n' "$1" >> "$MOCK_OUT/events.txt"; }
'''
class PackageTests(unittest.TestCase):
    def setUp(self):
        work=ROOT/'.test-work';work.mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=work);self.base=pathlib.Path(self.temp.name)
        self.payload=self.base/'payload';shutil.copytree(ROOT/'payload',self.payload)
        self.ports=self.base/'ports with spaces';self.data=self.base/'my gamedata ; $(echo ignored)';self.data.mkdir()
        (self.data/'game.toml').write_text('# own mock config\n');(self.data/'disc.cue').write_text('mock disc, not a game\n')
        self.control=self.base/'trusted control with spaces';self.control.mkdir();(self.control/'control.txt').write_text(CONTROL)
        (self.control/'mod_mock.txt').write_text('printf "mod\\n" >> "$MOCK_OUT/events.txt"\n')
        self.out=self.base/'out';self.out.mkdir()
        self.env=dict(os.environ, SRW3_CONTROL_DIR=str(self.control), MOCK_OUT=str(self.out), APPIMAGE='/unexpected/appimage')
    def tearDown(self): self.temp.cleanup()
    def archive(self,version='v1',mock=True):
        if mock:(self.payload/'srw3/srw3-runtime').write_bytes(MOCK)
        a=self.base/(version+'.zip');sha=tool.build(self.payload,a,version,mock);return a,sha
    def install(self,version='v1',mock=True):
        a,sha=self.archive(version,mock);tool.install(a,self.ports,sha);return a,sha
    def run_launcher(self,*args,env=None):
        return subprocess.run(['bash',str(self.ports/tool.LAUNCHER),*map(str,args)],cwd=self.base,env=env or self.env,capture_output=True,text=True,timeout=10)
    def events(self):
        p=self.out/'events.txt';return p.read_text().splitlines() if p.exists() else []
    def rewrite(self,a,edit):
        with zipfile.ZipFile(a) as z: entries=[(i,z.read(i)) for i in z.infolist()]
        b=self.base/'changed.zip'
        with zipfile.ZipFile(b,'w') as z:
            for info,data in edit(entries):z.writestr(copy.copy(info),data)
        return b,hashlib.sha256(b.read_bytes()).hexdigest()
    def assert_rejected_unchanged(self,a,sha):
        before={p.relative_to(self.ports).as_posix():p.read_bytes() for p in self.ports.rglob('*') if p.is_file() and not p.is_symlink()}
        with self.assertRaises((tool.PackageError,zipfile.BadZipFile)):tool.install(a,self.ports,sha)
        after={p.relative_to(self.ports).as_posix():p.read_bytes() for p in self.ports.rglob('*') if p.is_file() and not p.is_symlink()}
        self.assertEqual(before,after)
    def test_asset_free_skeleton_contains_no_runtime(self):
        a,sha=self.install(mock=False)
        self.assertFalse((self.ports/'srw3/srw3-runtime').exists())
        r=self.run_launcher('--gamedata',self.data);self.assertEqual(r.returncode,69,r.stderr)
    def test_missing_gamedata_is_explained(self):
        self.install();r=self.run_launcher();self.assertEqual(r.returncode,65);self.assertIn('Supply your own',r.stderr)
        self.assertFalse((self.out/'args.txt').exists())
    def test_first_launch_plain_pointer_paths_controls_and_runtime_contract(self):
        self.install();r=self.run_launcher('--gamedata',self.data);self.assertEqual(r.returncode,0,r.stderr)
        game=self.ports/'srw3';self.assertEqual((game/'gamedata.path').read_text(),str(self.data)+'\n')
        self.assertEqual((self.out/'args.txt').read_text().splitlines(),['--game',str(self.data/'game.toml'),'--disc',str(self.data/'disc.cue'),'--renderer','software','--memcard-dir',str(game/'saves'),'--no-launcher'])
        self.assertEqual((self.out/'cwd.txt').read_text().strip(),str(game))
        self.assertEqual((self.out/'sdl.txt').read_text().strip(),'mock guid,Mock Pad,a:b0,')
        self.assertEqual((self.out/'env.txt').read_text().splitlines(),[str(game),str(game/'cache'),str(game/'saves'),'unset'])
        self.assertEqual(self.events(),['control','mod','controls','platform:'+str(game/'srw3-runtime'),'runtime','finish'])
    def test_second_launch_uses_stored_gamedata(self):
        self.install();self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,0)
        self.assertEqual(self.run_launcher().returncode,0)
    def test_update_preserves_saves_settings_cache_unknown_and_pointer(self):
        self.install();self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,0)
        game=self.ports/'srw3';saved={}
        for rel,data in {'settings.toml':b'# player preferences\n','saves/card1.mcd':b'my memory card','cache/overlay.bin':b'my cached data','notes.txt':b'user file'}.items():
            p=game/rel;p.parent.mkdir(exist_ok=True);p.write_bytes(data)
        for p in game.rglob('*'):
            if p.is_file() and p.relative_to(game).as_posix() not in ['README.txt','defaults/settings.toml','srw3-runtime']:saved[p.relative_to(game).as_posix()]=p.read_bytes()
        (self.payload/'srw3/defaults/settings.toml').write_text('# new release defaults\n')
        a,sha=self.archive('v2');tool.install(a,self.ports,sha)
        self.assertEqual((game/'defaults/settings.toml').read_text(),'# new release defaults\n')
        for name,data in saved.items():self.assertEqual((game/name).read_bytes(),data,name)
        self.assertEqual(self.run_launcher().returncode,0)
        self.assertEqual((game/'settings.toml').read_bytes(),saved['settings.toml'])
    def test_empty_existing_settings_not_reseeded(self):
        self.install();(self.ports/'srw3/settings.toml').write_bytes(b'')
        self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,0)
        self.assertEqual((self.ports/'srw3/settings.toml').read_bytes(),b'')
    def test_alternate_disc_plain_relative_filename(self):
        self.install();(self.data/'disc.path').write_text('alternate disc.chd\n');(self.data/'alternate disc.chd').write_bytes(b'mock')
        self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,0)
        self.assertIn(str(self.data/'alternate disc.chd'),(self.out/'args.txt').read_text())
    def test_disc_traversal_rejected(self):
        self.install();(self.data/'disc.path').write_text('../outside.chd\n');(self.base/'outside.chd').write_bytes(b'outside')
        self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,65)
    def test_disc_symlink_escape_rejected(self):
        self.install();(self.data/'disc.cue').unlink();outside=self.base/'outside.cue';outside.write_text('outside');(self.data/'disc.cue').symlink_to(outside)
        self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,65)
    def test_multiline_pointer_rejected_without_execution(self):
        self.install();(self.ports/'srw3/gamedata.path').write_text(str(self.data)+'\ntouch '+str(self.base/'PWNED')+'\n')
        self.assertEqual(self.run_launcher().returncode,65);self.assertFalse((self.base/'PWNED').exists())
    def test_command_substitution_in_pointer_is_not_executed(self):
        self.install();(self.ports/'srw3/gamedata.path').write_text('$(touch '+str(self.base/'PWNED')+')\n')
        self.assertEqual(self.run_launcher().returncode,65);self.assertFalse((self.base/'PWNED').exists())
    def test_settings_symlink_rejected(self):
        self.install();outside=self.base/'outside';outside.write_text('untouched');(self.ports/'srw3/settings.toml').symlink_to(outside)
        self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,73);self.assertEqual(outside.read_text(),'untouched')
    def test_saves_symlink_rejected(self):
        self.install();outside=self.base/'outside';outside.mkdir();(self.ports/'srw3/saves').symlink_to(outside)
        self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,73);self.assertEqual(list(outside.iterdir()),[])
    def test_runtime_failure_preserved_finish_once_and_lock_removed(self):
        self.install();env=dict(self.env,MOCK_RC='7');r=self.run_launcher('--gamedata',self.data,env=env)
        self.assertEqual(r.returncode,7);self.assertEqual(self.events().count('finish'),1);self.assertFalse((self.ports/'srw3/.srw3-lock').exists())
    def test_platform_helper_failure_does_not_run_game(self):
        self.install();env=dict(self.env,MOCK_PLATFORM_RC='1');r=self.run_launcher('--gamedata',self.data,env=env)
        self.assertEqual(r.returncode,70);self.assertNotIn('runtime',self.events());self.assertEqual(self.events().count('finish'),1)
    def test_launch_lock_rejects_without_control_side_effects(self):
        self.install();(self.ports/'srw3/.srw3-lock').mkdir();r=self.run_launcher('--gamedata',self.data)
        self.assertEqual(r.returncode,75);self.assertEqual(self.events(),[])
    def test_update_lock_preserves_all_files(self):
        a,sha=self.install();(self.ports/'srw3/.srw3-lock').mkdir();self.assert_rejected_unchanged(a,sha)
    def test_missing_controls_fails_before_runtime(self):
        self.install();env=dict(self.env,SRW3_CONTROL_DIR=str(self.base/'absent'));self.assertEqual(self.run_launcher('--gamedata',self.data,env=env).returncode,66)
        self.assertFalse((self.ports/'srw3/.srw3-lock').exists())
    def test_malicious_cfw_name_rejected(self):
        self.install();(self.control/'control.txt').write_text(CONTROL+'\nCFW_NAME=../escape\n');self.assertEqual(self.run_launcher('--gamedata',self.data).returncode,66)
    def test_gptokeyb_command_has_no_eval(self):
        self.install();helper=self.base/'helper';helper.write_text('#!/bin/bash\nprintf "%s\\n" "$@" > "$MOCK_OUT/helper.txt"\n');helper.chmod(0o755)
        (self.control/'control.txt').write_text(CONTROL+f'\nGPTOKEYB="{helper} literal;touch"\n')
        self.assertEqual(self.run_launcher('--gamedata',self.data,env=dict(self.env,MOCK_WAIT_HELPER='1')).returncode,0)
        self.assertEqual((self.out/'helper.txt').read_text().splitlines(),['literal;touch','srw3-runtime'])
    def test_archive_sha_mismatch_no_change(self):
        a,sha=self.install();self.assert_rejected_unchanged(a,'0'*64)
    def test_member_hash_mismatch_no_change(self):
        a,_=self.install();b,sha=self.rewrite(a,lambda es:[(i,b'tamper' if i.filename==tool.LAUNCHER else d) for i,d in es]);self.assert_rejected_unchanged(b,sha)
    def test_archive_path_traversals_and_reserved_state_rejected(self):
        a,_=self.install()
        for name in ['../outside','/absolute','srw3/../../escape','srw3\\..\\escape','C:/escape','srw3/settings.toml','srw3/saves/card1.mcd','srw3/cache/payload','srw3/gamedata.path','srw3//README.txt']:
            with self.subTest(name=name):
                b,sha=self.rewrite(a,lambda es:[(zipfile.ZipInfo(name),b'x')]+[(i,d) for i,d in es if i.filename!=tool.LAUNCHER]);self.assert_rejected_unchanged(b,sha)
    def test_zip_symlink_rejected(self):
        a,_=self.install()
        def edit(es):
            for i,d in es:
                if i.filename==tool.LAUNCHER:i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16;d=b'../outside'
                yield i,d
        b,sha=self.rewrite(a,edit);self.assert_rejected_unchanged(b,sha)
    def test_duplicate_entry_rejected(self):
        a,_=self.install();b,sha=self.rewrite(a,lambda es:[es[0],es[0]]+es[2:]);self.assert_rejected_unchanged(b,sha)
    def test_destination_parent_symlink_rejected(self):
        a,sha=self.archive();outside=self.base/'outside';outside.mkdir();self.ports.symlink_to(outside)
        with self.assertRaises(tool.PackageError):tool.install(a,self.ports,sha)
        self.assertEqual(list(outside.iterdir()),[])
    def test_destination_leaf_symlink_rejected(self):
        a,sha=self.install();outside=self.base/'outside';outside.write_text('untouched');target=self.ports/'srw3/defaults/settings.toml';target.unlink();target.symlink_to(outside)
        with self.assertRaises(tool.PackageError):tool.install(a,self.ports,sha)
        self.assertEqual(outside.read_text(),'untouched')
    def test_real_elf_refused_by_builder(self):
        (self.payload/'srw3/srw3-runtime').write_bytes(b'\x7fELFnot-a-real-binary')
        with self.assertRaises(tool.PackageError):tool.build(self.payload,self.base/'bad.zip','bad',True)
    def test_mock_requires_explicit_builder_flag(self):
        (self.payload/'srw3/srw3-runtime').write_bytes(MOCK)
        with self.assertRaises(tool.PackageError):tool.build(self.payload,self.base/'bad.zip','bad',False)
    def test_archive_build_is_deterministic(self):
        a,first=self.archive();before=a.read_bytes();tool.build(self.payload,a,'v1',True)
        self.assertEqual(before,a.read_bytes());self.assertEqual(first,hashlib.sha256(a.read_bytes()).hexdigest())
    def test_pm_finish_exit_does_not_mask_game_failure(self):
        self.install();(self.control/'control.txt').write_text(CONTROL+'\npm_finish() { printf "finish\\n" >> "$MOCK_OUT/events.txt"; exit 99; }\n')
        self.assertEqual(self.run_launcher('--gamedata',self.data,env=dict(self.env,MOCK_RC='7')).returncode,7)
        self.assertFalse((self.ports/'srw3/.srw3-lock').exists())
    def test_long_lived_exit_helper_is_stopped(self):
        self.install();helper=self.base/'helper'
        helper.write_text('#!/bin/bash\ntrap \'printf "stopped\\n" > "$MOCK_OUT/helper-stopped.txt"; exit 0\' TERM\nprintf "%s\\n" "$$" > "$MOCK_OUT/helper.txt"\nwhile :; do sleep 0.01; done\n');helper.chmod(0o755)
        (self.control/'control.txt').write_text(CONTROL+f'\nGPTOKEYB="{helper}"\n')
        self.assertEqual(self.run_launcher('--gamedata',self.data,env=dict(self.env,MOCK_WAIT_HELPER='1')).returncode,0)
        self.assertEqual((self.out/'helper-stopped.txt').read_text(),'stopped\n')
        pid=int((self.out/'helper.txt').read_text())
        with self.assertRaises(ProcessLookupError):os.kill(pid,0)
    def test_mid_commit_failure_preserves_user_data_and_retry_recovers(self):
        self.install();game=self.ports/'srw3';(game/'settings.toml').write_text('player state')
        old_readme=(game/'README.txt').read_bytes()
        with (self.payload/tool.LAUNCHER).open('a') as f:f.write('\n# version two\n')
        (self.payload/'srw3/README.txt').write_text('version two readme')
        a,sha=self.archive('v2');replace=os.replace;calls=[]
        def fail_second(src,dst):
            calls.append(str(dst))
            if len(calls)==2:raise OSError('simulated I/O failure during commit')
            return replace(src,dst)
        with mock.patch.object(tool.os,'replace',side_effect=fail_second):
            with self.assertRaises(OSError):tool.install(a,self.ports,sha)
        self.assertIn('version two',(self.ports/tool.LAUNCHER).read_text())
        self.assertEqual((game/'README.txt').read_bytes(),old_readme)
        self.assertEqual((game/'settings.toml').read_text(),'player state')
        self.assertFalse((game/'.srw3-lock').exists())
        tool.install(a,self.ports,sha)
        self.assertEqual((game/'README.txt').read_text(),'version two readme')
        self.assertEqual((game/'settings.toml').read_text(),'player state')
    def test_bash_syntax(self):
        r=subprocess.run(['bash','-n',str(ROOT/'payload'/tool.LAUNCHER)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(PackageTests)
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    text=stream.getvalue();print(text,end='');(ROOT/'TEST-RESULTS.txt').write_text(text)
    (ROOT/'test-results.json').write_text(json.dumps({'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'passed':result.wasSuccessful(),'scope':'Host mock tests only; no device/real control.txt/game/runtime/third-party image execution','subtests':'Archive traversal test includes ten path variants; update preservation checks byte identity'},indent=2)+'\n')
    sys.exit(not result.wasSuccessful())
