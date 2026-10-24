#!/usr/bin/env python3
"""Authored mock runtime/BIOS/control scripts only; never launches game code."""
import hashlib
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

HERE=Path(__file__).resolve().parents[1]
FIXTURE=b'SRW3_SELF_AUTHORED_NOT_A_CHD\n'*3
CONTROL='''#!/bin/bash
printf 'control\\n' >> "$MOCK_OUT/events"
CFW_NAME=mock
GPTOKEYB=''
get_controls() {
    [[ -d "$GAMEDIR/.srw3-lock" ]] || return 91
    printf 'controls\\n' >> "$MOCK_OUT/events"
    sdl_controllerconfig='mock-guid,Authored Controller,a:b0,'
    return "${MOCK_CONTROLS_RC:-0}"
}
pm_platform_helper() {
    printf 'platform:%s\\n' "$1" >> "$MOCK_OUT/events"
    APPIMAGE=/mock/stale-platform-value
    return "${MOCK_PLATFORM_RC:-0}"
}
pm_finish() { printf 'finish\\n' >> "$MOCK_OUT/events"; exit "${MOCK_FINISH_RC:-0}"; }
pm_message() { printf 'message:%s\\n' "$1" >> "$MOCK_OUT/messages"; }
'''
RUNTIME='''#!/bin/bash
# SRW3_SELF_AUTHORED_MOCK
printf '%s\\n' "$@" > "$MOCK_OUT/args"
printf '%s\\n' "$PWD" > "$MOCK_OUT/cwd"
printf '%s\\n' "${APPIMAGE-unset}" "$PSX_OVERLAY_AUTOCOMPILE_OFF" "$SDL_GAMECONTROLLERCONFIG" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "${LD_LIBRARY_PATH-unset}" > "$MOCK_OUT/env"
[[ -d .srw3-lock ]] || exit 92
printf 'runtime\\n' >> "$MOCK_OUT/events"
printf 'runtime stdout\\n'; printf 'runtime stderr\\n' >&2
printf '%s\\n' "$$" > "$MOCK_OUT/game.pid"
if [[ ${MOCK_WAIT_HELPER:-0} == 1 ]]; then
    for ((i=0;i<100;i++)); do [[ -f "$MOCK_OUT/helper.args" ]] && break; sleep 0.01; done
fi
if [[ ${MOCK_RUNTIME_HOLD:-0} == 1 ]]; then
    trap 'printf "game-term\\n" >> "$MOCK_OUT/events"; exit 0' TERM
    printf 'ready\\n' > "$MOCK_OUT/ready"
    while :; do sleep 0.05; done
fi
exit "${MOCK_RC:-0}"
'''

class LauncherTests(unittest.TestCase):
    def setUp(self):
        work=HERE/'.test-work'; work.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=work)
        self.base=Path(self.tmp.name)
        self.ports=self.base/'ports with spaces'; self.ports.mkdir()
        shutil.copy(HERE/'launch_private.sh',self.ports/'SRW3 Private.sh')
        self.game=self.ports/'srw3-skip-v25'; self.game.mkdir()
        setup=self.game/'setup'; setup.mkdir()
        for name in ['first_run.sh','PRIVATE_NOTICE.txt']: shutil.copy(HERE/name,setup/name)
        shutil.copytree(HERE/'profile',setup/'profile')
        (setup/'profile/disc.sha256').write_text(hashlib.sha256(FIXTURE).hexdigest()+'\n')
        (setup/'profile/disc.size').write_text(str(len(FIXTURE))+'\n')
        for folder in ['bios','licenses','gamedata','libs']: (self.game/folder).mkdir()
        for name in ['bios/openbios.bin','bios/OpenBIOS.LICENSE','licenses/psxrecomp-LICENSE']:
            (self.game/name).write_text('AUTHORED MOCK ONLY; not BIOS or upstream software\n')
        (self.game/'srw3-runtime').write_text(RUNTIME); (self.game/'srw3-runtime').chmod(0o755)
        self.disc=self.game/'gamedata/owned ; $(touch NEVER).chd'; self.disc.write_bytes(FIXTURE)
        self.out=self.base/'out'; self.out.mkdir()
        self.controls=self.base/'trusted controls'; self.controls.mkdir()
        (self.controls/'control.txt').write_text(CONTROL)
        (self.controls/'mod_mock.txt').write_text('printf "mod\\n" >> "$MOCK_OUT/events"\n')
        self.env=dict(os.environ,SRW3_CONTROL_DIR=str(self.controls),MOCK_OUT=str(self.out),APPIMAGE='/unrelated/appimage',PSX_OVERLAY_AUTOCOMPILE_OFF='0',LD_LIBRARY_PATH='/trusted/portmaster/libs')
        self.processes=[]

    def tearDown(self):
        for proc in self.processes:
            if proc.poll() is None:
                proc.terminate()
                try: proc.communicate(timeout=3)
                except subprocess.TimeoutExpired: proc.kill(); proc.communicate(timeout=3)
        self.tmp.cleanup()

    def run_launch(self,*args,env=None,launcher=None):
        result=subprocess.run(['bash',str(launcher or self.ports/'SRW3 Private.sh'),*map(str,args)],cwd=self.base,env=env or self.env,capture_output=True,text=True,timeout=10)
        self.assertFalse((self.base/'NEVER').exists())
        return result

    def events(self):
        p=self.out/'events'; return p.read_text().splitlines() if p.exists() else []

    def assert_clean(self,finish=1):
        self.assertEqual(self.events().count('finish'),finish)
        self.assertFalse((self.game/'.srw3-lock').exists())

    def test_auto_first_run_controls_flags_environment_log_and_cleanup(self):
        r=self.run_launch(); self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual((self.out/'args').read_text().splitlines(),['--game',str(self.game/'game.toml'),'--disc',str(self.disc),'--bios',str(self.game/'bios/openbios.bin'),'--renderer','software','--memcard-dir',str(self.game/'saves'),'--no-launcher'])
        self.assertEqual((self.out/'cwd').read_text().strip(),str(self.game))
        self.assertEqual((self.out/'env').read_text().splitlines(),['unset','1','mock-guid,Authored Controller,a:b0,',str(self.game),str(self.game/'cache'),str(self.game/'saves'),str(self.game/'libs')+':/trusted/portmaster/libs'])
        self.assertEqual(self.events(),['control','mod','controls','platform:'+str(self.game/'srw3-runtime'),'runtime','finish'])
        log=(self.game/'logs/runtime.log').read_text(); self.assertIn('runtime stdout',log); self.assertIn('runtime stderr',log)
        self.assert_clean()

    def test_explicit_external_chd_then_remembered_path(self):
        external=self.base/'external owned.CHD'; self.disc.rename(external)
        r=self.run_launch('--chd',external); self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual((self.game/'selected-disc.path').read_text(),str(external)+'\n')
        self.assertEqual(self.run_launch().returncode,0)
        self.assertEqual(self.events().count('finish'),2)

    def test_player_settings_and_save_bytes_preserved(self):
        self.assertEqual(self.run_launch().returncode,0)
        saved={}
        for name in ['settings.toml','input.ini','keybinds.ini','bios.cfg','disc.cfg','saves/card1.mcd','cache/owner.bin','mods/state.toml','owner-note.txt']:
            path=self.game/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(b'owned\x00\xff\n'+name.encode()); saved[name]=path.read_bytes()
        self.assertEqual(self.run_launch().returncode,0)
        for name,data in saved.items(): self.assertEqual((self.game/name).read_bytes(),data,name)

    def test_cfw_parent_alias_resolves_to_physical_paths(self):
        alias=self.base/'roms alias'; alias.symlink_to(self.ports,target_is_directory=True)
        r=self.run_launch(launcher=alias/'SRW3 Private.sh'); self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual((self.out/'cwd').read_text().strip(),str(self.game))
        self.assert_clean()

    def test_game_root_alias_allowed_but_state_stays_physical(self):
        original=self.game; physical=self.base/'physical game'; original.rename(physical); original.symlink_to(physical,target_is_directory=True); self.game=physical
        r=self.run_launch(); self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual((self.out/'cwd').read_text().strip(),str(physical))
        self.assertIn(str(physical/'game.toml'),(self.out/'args').read_text())
        self.assert_clean()

    def test_settings_symlinks_rejected_even_under_canonical_root(self):
        target=self.base/'untouched'; target.write_bytes(b'original')
        for name in ['settings.toml','input.ini','keybinds.ini','bios.cfg','disc.cfg']:
            with self.subTest(name=name):
                link=self.game/name; link.symlink_to(target)
                r=self.run_launch(); self.assertEqual(r.returncode,73,r.stderr); link.unlink()
        self.assertEqual(target.read_bytes(),b'original'); self.assertNotIn('runtime',self.events())

    def test_nested_mod_settings_symlink_rejected(self):
        (self.game/'mods').mkdir(); target=self.base/'untouched'; target.write_bytes(b'original'); (self.game/'mods/state.toml').symlink_to(target)
        self.assertEqual(self.run_launch().returncode,73); self.assert_clean()

    def test_save_and_log_symlinks_rejected(self):
        target=self.base/'untouched'; target.write_bytes(b'original')
        for name in ['saves/card1.mcd','saves/card2.mcd','logs/runtime.log']:
            with self.subTest(name=name):
                path=self.game/name; path.parent.mkdir(exist_ok=True); path.symlink_to(target)
                self.assertEqual(self.run_launch().returncode,73); path.unlink()
        self.assertEqual(target.read_bytes(),b'original'); self.assertNotIn('runtime',self.events())

    def test_missing_runtime_bios_and_licenses_fail_before_hash_seed(self):
        for name in ['srw3-runtime','bios/openbios.bin','bios/OpenBIOS.LICENSE','licenses/psxrecomp-LICENSE','setup/PRIVATE_NOTICE.txt']:
            with self.subTest(name=name):
                path=self.game/name; data=path.read_bytes(); mode=path.stat().st_mode; path.unlink()
                r=self.run_launch(); self.assertEqual(r.returncode,69,r.stderr)
                path.write_bytes(data); path.chmod(mode)
        self.assertFalse((self.game/'game.toml').exists()); self.assertNotIn('runtime',self.events())

    def test_missing_setup_helper_releases_lock_before_controls(self):
        (self.game/'setup/first_run.sh').unlink()
        self.assertEqual(self.run_launch().returncode,69)
        self.assertEqual(self.events(),[]); self.assert_clean(finish=0)

    def test_library_directory_symlink_rejected(self):
        (self.game/'libs').rmdir(); target=self.base/'external-libs'; target.mkdir()
        (self.game/'libs').symlink_to(target,target_is_directory=True)
        self.assertEqual(self.run_launch().returncode,69); self.assert_clean()

    def test_required_portmaster_function_missing_releases_lock(self):
        with (self.controls/'control.txt').open('a') as f:f.write('\nunset -f pm_platform_helper\n')
        self.assertEqual(self.run_launch().returncode,66); self.assert_clean(finish=0)

    def test_runtime_must_be_executable(self):
        (self.game/'srw3-runtime').chmod(0o644)
        self.assertEqual(self.run_launch().returncode,69); self.assert_clean()

    def test_required_assets_may_not_be_symlinks(self):
        target=self.base/'fake'; target.write_text('mock')
        for name in ['bios/openbios.bin','bios/OpenBIOS.LICENSE','licenses/psxrecomp-LICENSE']:
            with self.subTest(name=name):
                path=self.game/name; original=path.read_bytes(); path.unlink(); path.symlink_to(target)
                self.assertEqual(self.run_launch().returncode,69); path.unlink(); path.write_bytes(original)
        self.assertNotIn('runtime',self.events())

    def test_missing_or_ambiguous_disc_does_not_run(self):
        self.disc.unlink(); self.assertEqual(self.run_launch().returncode,65)
        self.disc.write_bytes(FIXTURE); (self.game/'gamedata/second.chd').write_bytes(FIXTURE)
        self.assertEqual(self.run_launch().returncode,65); self.assertNotIn('runtime',self.events())

    def test_hash_mismatch_does_not_run(self):
        self.disc.write_bytes(b'X'*len(FIXTURE)); self.assertEqual(self.run_launch().returncode,65)
        self.assertFalse((self.game/'game.toml').exists()); self.assert_clean()

    def test_live_lock_blocks_even_control_side_effects(self):
        lock=self.game/'.srw3-lock'; lock.mkdir()
        self.assertEqual(self.run_launch().returncode,75); self.assertEqual(self.events(),[]); self.assertTrue(lock.is_dir())

    def test_runtime_failure_preserves_status_and_finish_once(self):
        self.assertEqual(self.run_launch(env=dict(self.env,MOCK_RC='7',MOCK_FINISH_RC='99')).returncode,7)
        self.assert_clean()

    def test_controls_failure_calls_finish_once(self):
        self.assertEqual(self.run_launch(env=dict(self.env,MOCK_CONTROLS_RC='1')).returncode,66)
        self.assertNotIn('runtime',self.events()); self.assert_clean()

    def test_platform_failure_does_not_start_game(self):
        self.assertEqual(self.run_launch(env=dict(self.env,MOCK_PLATFORM_RC='1')).returncode,70)
        self.assertNotIn('runtime',self.events()); self.assert_clean()

    def test_missing_control_is_explained_without_runtime(self):
        self.assertEqual(self.run_launch(env=dict(self.env,SRW3_CONTROL_DIR=str(self.base/'absent'))).returncode,66)
        self.assert_clean(finish=0)

    def test_unsafe_cfw_name_rejected(self):
        with (self.controls/'control.txt').open('a') as f:f.write('\nCFW_NAME=../escape\n')
        self.assertEqual(self.run_launch().returncode,66); self.assert_clean(finish=0)

    def test_xdg_control_discovery_uses_only_authored_mock(self):
        # Never source an actual installed PortMaster script as a test.
        if any(Path(p).exists() for p in ['/opt/system/Tools/PortMaster/control.txt','/opt/tools/PortMaster/control.txt']):
            self.skipTest('An earlier discovery location exists; official scripts must not run in mocks.')
        xdg=self.base/'xdg'; xdg.mkdir(); shutil.copytree(self.controls,xdg/'PortMaster')
        env=dict(self.env,XDG_DATA_HOME=str(xdg)); env.pop('SRW3_CONTROL_DIR')
        r=self.run_launch(env=env); self.assertEqual(r.returncode,0,r.stderr); self.assert_clean()

    def test_exit_helper_arguments_no_eval_and_helper_cleanup(self):
        helper=self.base/'helper'
        helper.write_text('''#!/bin/bash
printf '%s\\n' "$@" > "$MOCK_OUT/helper.args"
printf '%s\\n' "$$" > "$MOCK_OUT/helper.pid"
trap 'printf "helper-term\\n" >> "$MOCK_OUT/events"; exit 0' TERM
while :; do sleep 0.05; done
'''); helper.chmod(0o755)
        with (self.controls/'control.txt').open('a') as f:f.write(f"\nGPTOKEYB='{helper} literal;touch'\n")
        r=self.run_launch(env=dict(self.env,MOCK_WAIT_HELPER='1')); self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual((self.out/'helper.args').read_text().splitlines(),['literal;touch','srw3-runtime'])
        pid=int((self.out/'helper.pid').read_text())
        with self.assertRaises(ProcessLookupError): os.kill(pid,0)
        self.assertIn('helper-term',self.events()); self.assert_clean()

    def test_missing_exit_helper_fails_before_runtime(self):
        with (self.controls/'control.txt').open('a') as f:f.write("\nGPTOKEYB='/not/installed/helper'\n")
        self.assertEqual(self.run_launch().returncode,70); self.assertNotIn('runtime',self.events()); self.assert_clean()

    def test_term_stops_child_then_finishes_and_releases_lock(self):
        proc=subprocess.Popen(['bash',str(self.ports/'SRW3 Private.sh')],cwd=self.base,env=dict(self.env,MOCK_RUNTIME_HOLD='1'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.processes.append(proc)
        end=time.monotonic()+5
        while not (self.out/'ready').exists() and proc.poll() is None and time.monotonic()<end: time.sleep(0.01)
        self.assertTrue((self.out/'ready').exists())
        self.assertTrue((self.game/'.srw3-lock').is_dir())
        proc.send_signal(signal.SIGTERM); stdout,stderr=proc.communicate(timeout=5)
        self.assertEqual(proc.returncode,143,stderr)
        pid=int((self.out/'game.pid').read_text())
        with self.assertRaises(ProcessLookupError): os.kill(pid,0)
        self.assertIn('game-term',self.events()); self.assert_clean()

    def test_no_private_libs_keeps_platform_environment(self):
        (self.game/'libs').rmdir()
        r=self.run_launch(); self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual((self.out/'env').read_text().splitlines()[-1],'/trusted/portmaster/libs')

    def test_bad_arguments_are_rejected_before_control(self):
        for args in [('--other',),('--chd',),('--chd','')]: self.assertEqual(self.run_launch(*args).returncode,64)
        self.assertEqual(self.events(),[])

if __name__=='__main__': unittest.main(verbosity=2)
