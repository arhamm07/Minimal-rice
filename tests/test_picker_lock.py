"""Exercise the Hyprland launcher bindings without opening any real picker."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(shutil.which('lua') and shutil.which('flock'), 'needs lua and flock')
class PickerLockTests(unittest.TestCase):
    def test_shared_guard_and_release(self):
        root = Path(__file__).resolve().parents[1]
        lua = """
        local function action(c) return c end
        hl = {dsp={exec_cmd=action, focus=action, window={cycle_next=action, move=action}}, bind=function(k,c)
            if k == "SUPER + R" or k == "SUPER + H" or k == "SUPER + SHIFT + H" then
                print(c)
            end
        end}
        dofile("config/hypr/minimal-workflow.lua")
        """
        bindings = subprocess.check_output(['lua', '-e', lua], cwd=root, text=True).splitlines()
        self.assertEqual(len(bindings), 3)
        with tempfile.TemporaryDirectory() as runtime:
            env = dict(os.environ, XDG_RUNTIME_DIR=runtime, WAYLAND_DISPLAY='test')
            probes = []
            for command in bindings:
                prefix, separator, _ = command.partition('.lock" ')
                self.assertTrue(separator)
                probes.append(prefix + separator + '/usr/bin/echo opened')
            lock = Path(runtime) / 'minimal-picker-test.lock'
            import fcntl
            with lock.open('w') as held:
                fcntl.flock(held, fcntl.LOCK_EX)
                for probe in probes:
                    self.assertEqual(subprocess.check_output(['sh', '-c', probe], env=env, timeout=2), b'')
            for probe in probes:
                self.assertEqual(subprocess.check_output(['sh', '-c', probe], env=env, timeout=2), b'opened\n')
