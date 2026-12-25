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
        local dispatchers = setmetatable({}, {__index=function() return action end})
        local seen = {}
        hl = {dsp=setmetatable({window=dispatchers, workspace=dispatchers}, getmetatable(dispatchers)), bind=function(k,c)
            local keys = {}
            for key in k:lower():gmatch("[^ +]+") do table.insert(keys, key) end
            table.sort(keys)
            local chord = table.concat(keys, "+")
            assert(not seen[chord], "Duplicate binding: " .. k)
            seen[chord] = true
            if k == "SUPER + Space" or k == "SUPER + H" or k == "SUPER + SHIFT + H" then
                print(c)
            end
        end}
        assert(load(io.read("*a")))()
        """
        from scripts import install
        config = install.keybinds({'clipboard'}).decode()
        bindings = subprocess.check_output(['lua', '-e', lua], cwd=root, text=True, input=config).splitlines()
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
