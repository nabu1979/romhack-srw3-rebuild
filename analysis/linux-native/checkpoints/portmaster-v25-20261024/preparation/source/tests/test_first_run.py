#!/usr/bin/env python3
"""Self-authored fixtures only. Never executes a game, BIOS, or external script."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest

HERE = Path(__file__).resolve().parents[1]
WORK = HERE / '.test-work'
FIXTURE = b'SRW3_SELF_AUTHORED_NOT_A_CHD\n' * 3

class FirstRunTests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=WORK)
        self.base = Path(self.tmp.name)
        self.bundle = self.base / 'trusted bundle'
        self.bundle.mkdir()
        shutil.copy(HERE / 'first_run.sh', self.bundle)
        shutil.copytree(HERE / 'profile', self.bundle / 'profile')
        (self.bundle / 'profile/disc.sha256').write_text(hashlib.sha256(FIXTURE).hexdigest()+'\n')
        (self.bundle / 'profile/disc.size').write_text(str(len(FIXTURE))+'\n')
        self.root = self.base / 'player state'
        self.root.mkdir()
        self.disc = self.base / "owner's disc ; $(touch NEVER_CREATED).chd"
        self.disc.write_bytes(FIXTURE)

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, *args, ok=None, root=None, env=None):
        result = subprocess.run(['bash', str(self.bundle/'first_run.sh'), '--state-dir', str(root or self.root), *map(str,args)], cwd=self.base, text=True, capture_output=True, env=env)
        if ok is True:
            self.assertEqual(result.returncode, 0, result.stderr)
        if ok is False:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse((self.base/'NEVER_CREATED').exists())
        return result

    def selected(self):
        return self.call('--chd', self.disc, ok=True)

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file() and not p.is_symlink()}

    def test_seed_and_persist_then_reuse(self):
        result = self.selected()
        self.assertEqual(result.stdout.rstrip('\n'), str(self.disc))
        self.assertEqual((self.root/'game.toml').read_bytes(), (HERE/'profile/game.toml').read_bytes())
        self.assertEqual((self.root/'selected-disc.path').read_text(), str(self.disc)+'\n')
        before = self.snapshot()
        self.call(ok=True)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root/'.srw3-lock').exists())

    def test_handheld_defaults_preserve_user_changes(self):
        self.selected()
        self.assertEqual(tomllib.loads((self.root/'settings.toml').read_text())['video']['fullscreen'], 1)
        self.assertIn('up = dpup,lefty-', (self.root/'input.ini').read_text())
        self.assertIn('right = dpright,leftx+', (self.root/'input.ini').read_text())
        (self.root/'input.ini').write_text('owner custom input\n')
        (self.root/'settings.toml').write_text('owner custom settings\n')
        self.call(ok=True)
        self.assertEqual((self.root/'input.ini').read_text(), 'owner custom input\n')
        self.assertEqual((self.root/'settings.toml').read_text(), 'owner custom settings\n')

    def test_single_auto_candidate(self):
        (self.root/'gamedata').mkdir()
        auto = self.root/'gamedata/Owned Game.CHD'
        auto.write_bytes(FIXTURE)
        result = self.call(ok=True)
        self.assertEqual(result.stdout.rstrip(), str(auto))

    def test_missing_auto_candidate(self):
        self.call(ok=False)
        self.assertEqual(self.snapshot(), {})

    def test_multiple_candidates_are_not_chosen(self):
        (self.root/'gamedata').mkdir()
        for name in ['a.chd','b.CHD']:
            (self.root/'gamedata'/name).write_bytes(FIXTURE)
        self.call(ok=False)
        self.assertFalse((self.root/'selected-disc.path').exists())

    def test_same_size_wrong_hash_leaves_state_unchanged(self):
        self.selected()
        before = self.snapshot()
        wrong = self.base/'wrong.chd'; wrong.write_bytes(b'X'*len(FIXTURE))
        self.call('--chd', wrong, ok=False)
        self.assertEqual(self.snapshot(), before)

    def test_wrong_size_no_seed(self):
        self.disc.write_bytes(b'wrong')
        self.call('--chd', self.disc, ok=False)
        self.assertEqual(self.snapshot(), {})

    def test_changed_disc_rehashed_each_launch(self):
        self.selected()
        self.disc.write_bytes(b'X'*len(FIXTURE))
        self.call(ok=False)

    def test_saved_missing_path_does_not_silently_switch(self):
        self.selected(); self.disc.unlink()
        (self.root/'gamedata').mkdir()
        (self.root/'gamedata/other.chd').write_bytes(FIXTURE)
        self.call(ok=False)

    def test_explicit_reselection_of_same_supported_bytes(self):
        self.selected()
        second = self.base/'moved.chd'; second.write_bytes(FIXTURE)
        self.call('--chd', second, ok=True)
        self.assertEqual((self.root/'selected-disc.path').read_text(), str(second)+'\n')

    def test_user_preferences_saves_caches_unknown_files_survive(self):
        self.selected()
        for name in ['settings.toml','input.ini','keybinds.ini','bios.cfg','disc.cfg','mods/state.toml','saves/card1.mcd','cache/private.bin','overlay_captures.json','notes.txt']:
            path = self.root/name; path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b'player owned\x00\xff\n'+name.encode())
        before = self.snapshot()
        self.call(ok=True)
        self.assertEqual(self.snapshot(), before)

    def test_template_update_conflict_preserves_all_state(self):
        self.selected(); before = self.snapshot()
        with (self.bundle/'profile/game.toml').open('a') as f: f.write('# newer version\n')
        self.call(ok=False)
        self.assertEqual(self.snapshot(), before)

    def test_existing_user_game_config_conflict(self):
        (self.root/'game.toml').write_text('USER CONFIG\n')
        before=self.snapshot(); self.call('--chd',self.disc,ok=False)
        self.assertEqual(self.snapshot(),before)

    def test_modified_profile_rejected(self):
        for name, value in [('disc.sha256','$(touch NEVER_CREATED)\n'),('disc.sha256','a'*64+'\nsecond\n'),('disc.size','-1\n'),('disc.size','01\n')]:
            with self.subTest(name=name,value=value):
                path=self.bundle/'profile'/name; original=path.read_bytes(); path.write_text(value)
                self.call('--chd', self.disc, ok=False); path.write_bytes(original)
        self.assertEqual(self.snapshot(),{})

    def test_saved_pointer_must_be_plain_one_line_absolute(self):
        for contents in ['relative.chd\n',str(self.disc)+'\nsecond\n','\n',str(self.disc)+'\r\n']:
            with self.subTest(contents=contents):
                (self.root/'selected-disc.path').write_text(contents)
                self.call(ok=False)
        self.assertFalse((self.root/'game.toml').exists())

    def test_nul_or_oversized_pointer_rejected(self):
        for contents in [str(self.disc).encode()+b'\x00\n', b'/' + b'x'*4097]:
            (self.root/'selected-disc.path').write_bytes(contents)
            self.call(ok=False)
        self.assertFalse((self.root/'game.toml').exists())

    def test_nul_profile_rejected(self):
        profile=self.bundle/'profile/disc.sha256'
        profile.write_bytes(profile.read_bytes().rstrip(b'\n')+b'\x00\n')
        self.call('--chd',self.disc,ok=False)
        self.assertEqual(self.snapshot(),{})

    def test_newline_path_rejected(self):
        disc=self.base/'bad\npath.chd'; disc.write_bytes(FIXTURE)
        self.call('--chd',disc,ok=False)

    def test_state_symlink_components_rejected(self):
        link=self.base/'link'; link.symlink_to(self.root,target_is_directory=True)
        self.call('--chd',self.disc,root=link,ok=False)

    def test_state_file_symlinks_rejected(self):
        target=self.base/'untouched'; target.write_bytes(b'untouched')
        for name in ['settings.toml','selected-disc.path','game.toml','input.ini']:
            with self.subTest(name=name):
                path=self.root/name; path.symlink_to(target)
                self.call('--chd',self.disc,ok=False); path.unlink()
        self.assertEqual(target.read_bytes(),b'untouched')

    def test_state_directory_symlinks_rejected(self):
        target=self.base/'elsewhere'; target.mkdir()
        for name in ['saves','cache','logs','gamedata']:
            with self.subTest(name=name):
                path=self.root/name; path.symlink_to(target,target_is_directory=True)
                args=[] if name=='gamedata' else ['--chd',self.disc]
                self.call(*args,ok=False); path.unlink()

    def test_lock_not_removed_when_not_owned(self):
        lock=self.root/'.srw3-lock'; lock.mkdir()
        result=self.call('--chd',self.disc,ok=False)
        self.assertEqual(result.returncode,75)
        self.assertTrue(lock.is_dir())

    def test_source_api_preserves_caller_lock_and_never_launches(self):
        lock=self.root/'.srw3-lock'; lock.mkdir()
        script='source "$1"; srw3_first_run_locked "$2" "$3" "$4" || exit $?; printf "%s\\n%s\\n" "$SRW3_PREPARED_DISC" "$SRW3_PREPARED_GAME"'
        result=subprocess.run(['bash','-c',script,'test',str(self.bundle/'first_run.sh'),str(self.root),str(self.disc),str(self.bundle)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.splitlines(),[str(self.disc),str(self.root/'game.toml')])
        self.assertTrue(lock.is_dir())

    def test_source_api_requires_caller_lock(self):
        script='source "$1"; srw3_first_run_locked "$2" "$3" "$4"'
        result=subprocess.run(['bash','-c',script,'test',str(self.bundle/'first_run.sh'),str(self.root),str(self.disc),str(self.bundle)],capture_output=True,text=True)
        self.assertEqual(result.returncode,75)

    def test_wrong_arguments_and_extension(self):
        self.call('--unknown',ok=False)
        self.call('--chd',ok=False)
        self.call('--chd','',ok=False)
        wrong=self.base/'disc.bin'; wrong.write_bytes(FIXTURE)
        self.call('--chd',wrong,ok=False)

    def test_public_template_and_known_disc_metadata(self):
        config=tomllib.loads((HERE/'profile/game.toml').read_text())
        self.assertEqual(config['controller']['p1_device'],'auto')
        self.assertEqual(config['controller']['default_mode'],'digital')
        self.assertEqual(config['video']['renderer'],'software')
        self.assertEqual(config['game']['id'],'SLPS-02530')
        for field in ['load_address','entry_pc','text_size','stack_base','exe']: self.assertIn(field,config['game'])
        self.assertIn('seeds',config['recompiler'])
        self.assertNotIn('disc',config['game'])
        self.assertNotIn('netplay',config)
        self.assertEqual((HERE/'profile/disc.size').read_text(),'347569213\n')
        self.assertEqual((HERE/'profile/disc.sha256').read_text(),'f5da2a09288cbc89bf639a59b478913179dea7581787d0f807bd85f739b93b97\n')
        self.assertNotIn('/workspace/',(HERE/'profile/game.toml').read_text())

if __name__=='__main__': unittest.main(verbosity=2)
